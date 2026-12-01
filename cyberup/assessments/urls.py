from django.urls import path

from . import views

app_name = "assessments"

urlpatterns = [
    path("", views.assessment_list, name="list"),
    path("nouvelle/", views.assessment_create, name="create"),
    path("<uuid:pk>/", views.assessment_detail, name="detail"),
    path("<uuid:pk>/reponses/<uuid:req_pk>/", views.answer_save, name="answer"),
    path("<uuid:pk>/valider/", views.assessment_validate, name="validate"),
]
