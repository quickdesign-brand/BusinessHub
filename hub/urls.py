from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from directory import views, conversations, updates

urlpatterns = [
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
