from django.urls import path
from .views import *

urlpatterns = [
    path("", home, name="home"),
    path("registration/", registration, name="registration"),
    path("confirm_email/", confirm_email, name="confirm_email"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("borrow/<int:copy_id>/", request_borrow, name="request_borrow"),
    path("return/<int:borrow_id>/", request_return, name="request_return"),
    path("book/<int:book_id>/", book_detail, name="book_detail"),
    path("moderator/", moderator, name="moderator"),
    path("approve/<int:borrow_id>/", approve_borrow, name="approve_borrow"),
    path("reject/<int:borrow_id>/", reject_borrow, name="reject_borrow"),
    path("return-book/<int:borrow_id>/", return_borrow, name="return_borrow"),
    path("profile/", profile, name="profile"),
]