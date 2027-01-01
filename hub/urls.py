from django.urls import path
from django.contrib import admin
from directory import support
from django.contrib.auth.views import LoginView, LogoutView
from directory import operations, library, business, views, conversations, updates

urlpatterns = [
    path('admin/',admin.site.urls),
    path('support/',support.cases,name='support'),
    path('work/', operations.work, name='work'),
    path('quotes/<int:pk>/issue/', operations.issue, name='issue'),
    path('invoices/<int:pk>/', operations.invoice, name='invoice'),
    path('library/', library.library, name='library'),
    path('collections/<uuid:key>/', library.collection, name='collection'),
    path('discover/', library.discover, name='discover'),
    path('business/', business.dashboard, name='dashboard'),
    path('business/<int:pk>/', business.lead, name='lead'),
    path('quotes/<int:pk>/', business.quote, name='quote'),
    path('updates/', updates.updates),
    path('inbox/<int:pk>/read/', updates.read),
    path('inbox/<int:pk>/', conversations.conversation, name='conversation'),
    path('',views.home),
    path('login/',LoginView.as_view(template_name='form.html',extra_context={'title':'Sign in'}),name='login'),
    path('logout/',LogoutView.as_view(next_page='/')),
    path('register/',views.register),
    path('studio/',views.editor),
    path('photos/<int:pk>/',views.photo),
    path('contact/<int:pk>/',views.enquire),
    path('inbox/',views.inbox),
]
