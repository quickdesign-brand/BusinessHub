from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from .models import Case, Review, Studio

admin.site.site_header = 'Business Hub · Operations'
admin.site.site_title = 'Business Hub'
admin.site.index_title = 'Trust, support and moderation'


class Restricted(admin.ModelAdmin):
    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class Decision(forms.ModelForm):
    class Meta:
        model = Case
        fields = ['status','response']

    def clean(self):
        data = super().clean()
        case = self.instance
        if data.get('status') in ('Resolved','Declined') and not data.get('response'):
            raise forms.ValidationError('Explain the outcome to the requester.')
        if case.kind == 'Verification' and data.get('status') == 'Resolved':
            if not case.studio or case.studio.hidden or case.studio.name != case.submitted_name:
                raise forms.ValidationError('Studio unavailable or renamed. Request fresh evidence.')
        return data


@admin.register(Case)
class CaseAdmin(Restricted):
    form = Decision
    list_display = ['id','kind','subject','requester','submitted_name','status','updated']
    list_filter = ['status','kind','created']
    search_fields = ['=id','requester__username','subject','submitted_name']
    readonly_fields = ['requester','kind','studio','submitted_name','subject','details','created','updated']
    ordering = ['-updated']
    fieldsets = [
        ('Request',{'fields':readonly_fields}),
        ('Decision',{'fields':['status','response'],'description':
         'For verification, resolve only after independently checking ownership and the submitted name. Declining a verification revokes the badge.'})]

    def has_change_permission(self,request,obj=None):
        if obj and (obj.requester_id == request.user.pk or
                    (obj.kind=='Verification' and not request.user.has_perm('directory.verify_business'))):
            return False
        return super().has_change_permission(request,obj)

    def save_model(self,request,obj,form,change):
        if not self.has_change_permission(request,obj):
            raise PermissionDenied
        if obj.kind=='Verification' and obj.studio_id and 'status' in form.changed_data:
            if obj.status=='Resolved':
                changed = Studio.objects.filter(pk=obj.studio_id,owner=obj.requester,
                    name=obj.submitted_name,hidden=False).update(verified_name=obj.submitted_name)
                if not changed:
                    raise PermissionDenied
            else:
                Studio.objects.filter(pk=obj.studio_id).update(verified_name='')
        super().save_model(request,obj,form,change)


@admin.register(Studio)
class StudioAdmin(Restricted):
    list_display = ['id','name','owner','area','verified_name','hidden']
    readonly_fields = ['name','owner','area','style','bio','verified_name']
    fields = [*readonly_fields,'hidden']
    list_filter = ['hidden','area']
    search_fields = ['name','owner__username']

    def has_change_permission(self,request,obj=None):
        return (not obj or obj.owner_id!=request.user.pk) and super().has_change_permission(request,obj)

    def save_model(self,request,obj,form,change):
        if obj.hidden:
            obj.verified_name=''
        obj.save(update_fields=['hidden','verified_name'] if obj.hidden else ['hidden'])


@admin.register(Review)
class ReviewAdmin(Restricted):
    list_display = ['id','studio','customer','rating','hidden']
    readonly_fields = ['studio','customer','rating','comment']
    fields = [*readonly_fields,'hidden']
    list_filter = ['hidden','rating']
    search_fields = ['studio__name','customer__username','comment']

    def has_change_permission(self,request,obj=None):
        if obj and request.user.pk in (obj.studio.owner_id,obj.customer_id):
            return False
        return super().has_change_permission(request,obj)

    def save_model(self,request,obj,form,change):
        obj.save(update_fields=['hidden'])
