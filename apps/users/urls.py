from django.urls import path
from . import views

urlpatterns = [
    # Regions
    path("regions/",                       views.RegionListCreateView.as_view()),
    path("regions/<int:region_id>/",       views.RegionDetailView.as_view()),
    # Categories
    path("categories/",                    views.CategoryListCreateView.as_view()),
    path("categories/<int:category_id>/",  views.CategoryDetailView.as_view()),
    # Users
    path("",                               views.UserListCreateView.as_view()),
    path("<int:user_id>/",                 views.UserDetailView.as_view()),
    # User interests
    path("<int:user_id>/interests/",       views.UserInterestListCreateView.as_view()),
    path("interests/<int:interest_id>/",   views.UserInterestDetailView.as_view()),
]
