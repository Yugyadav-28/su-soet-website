from django.urls import path
from . import views

app_name = 'portal'

urlpatterns = [
    path('', views.home, name='home'),
    path('academics/', views.academics_list, name='academics_list'),
    path('academics/<slug:slug>/', views.course_detail, name='course_detail'),
    path('academics/<slug:slug>/notes/', views.course_notes, name='course_notes'),
    path('academics/<slug:slug>/pyqs/', views.course_pyqs, name='course_pyqs'),
    path('events/', views.events_list, name='events_list'),
    path('announcements/', views.announcements_list, name='announcements_list'),
    path('people/', views.people_list, name='people_list'),
]
