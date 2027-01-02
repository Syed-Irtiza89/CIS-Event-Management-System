from django.urls import path
from . import views

urlpatterns = [
    path("events/", views.event_list, name="event_list"),
    path("events/<int:event_id>/register/", views.register, name="register"),
    path("events/<int:event_id>/cancel/", views.cancel, name="cancel"),
    path("organizer/events/create/", views.create_event, name="create_event"),
    path("organizer/events/<int:event_id>/edit/", views.edit_event, name="edit_event"),
    path("organizer/events/<int:event_id>/cancel/", views.cancel_event, name="cancel_event"),
    path("organizer/events/<int:event_id>/participants/", views.participants, name="participants"),
        path("organizer/events/<int:event_id>/delete/", views.delete_event, name="delete_event"),
            path("events/<int:event_id>/", views.event_detail, name="event_detail"),
    path("my-registrations/", views.my_registrations, name="my_registrations"),
    path("organizer/", views.organizer_dashboard, name="organizer_dashboard"),
    path("organizer/events/", views.organizer_events, name="organizer_events"),
    path("organizer/competitions/", views.organizer_competitions, name="organizer_competitions"),
    path("organizer/participants/", views.organizer_participants, name="organizer_participants"),
    path("organizer/participants/<int:event_id>/", views.organizer_participants, name="organizer_participants_event"),
    path("organizer/registrations/<int:registration_id>/review/", views.registration_review, name="registration_review"),
    path("organizer/events/<int:event_id>/export/", views.participants_export, name="participants_export"),
    path("organizer/events/<int:event_id>/duplicate/", views.duplicate_event, name="duplicate_event"),
]