from django.urls import path
from .views import *



urlpatterns = [
    path('', home, name='home'),
    path('registration/', registration, name='registration'),
    path('confirm_email/', confirm_email, name='confirm_email'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('book/<int:book_id>/', book_detail, name='book_detail'),
    path('borrow/<int:copy_id>/', request_borrow, name='request_borrow'),
    path('borrow/<int:borrow_id>/return/', request_return, name='request_return'),
    path('borrow/<int:borrow_id>/action/<str:action>/', borrow_action, name='borrow_action'),
]