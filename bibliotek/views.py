from django.shortcuts import render, redirect
from .models import *
from django.contrib.auth.models import User
from django.contrib.auth import login, logout, authenticate
from django.core.mail import send_mail
from random import randint
from django.contrib.auth.decorators import login_required
from django.db.models import Q


def registration(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_active=False
        )
        code = str(randint(100000, 999999))
        EmailConfirm.objects.create(user=user, code=code)
        send_mail(
            "Подтверждение почты",
            f"Ваш код: {code}",
            None,
            [email]
        )
        return redirect("confirm_email")
    return render(request, "registration.html")







def confirm_email(request):
    if request.method == "POST":
        username = request.POST.get("username")
        code = request.POST.get("code")
        user = User.objects.filter(username=username).first()
        if user:
            code_obj = EmailConfirm.objects.filter(user=user).first()
            if code_obj and code_obj.code == code:
                user.is_active = True
                user.save()
                code_obj.delete()
                login(request, user)
                return redirect("home")
    return render(request, "confirm_email.html")





def login_view(request):
    if request.method == "POST":
        user = authenticate(request,username=request.POST.get("username"),password=request.POST.get("password"))
        if user:
            login(request, user)
            return redirect("home")
    return render(request, "login.html")





def logout_view(request):
    logout(request)
    return redirect("home")






@login_required
def request_borrow(request, copy_id):
    if request.method == "POST":
        book = BookCopy.objects.get(id=copy_id)
        if book.is_available:
            Borrow.objects.create(user=request.user, book_copy=book)
    return redirect("home")






@login_required
def request_return(request, borrow_id):
    if request.method == "POST":
        borrow = Borrow.objects.get(id=borrow_id, user=request.user)
        if borrow.status == "approved":
            borrow.status = "return_requested"
            borrow.save()
    return redirect("home")








def home(request):
    books = Book.objects.all()
    categories = Category.objects.all()
    search = request.GET.get("q", "")
    category = request.GET.get("category", "")
    if search:
        books = books.filter(
            Q(title__icontains=search) | Q(author__icontains=search))
    if category:
        books = books.filter(category_id=category)
    my_borrows = Borrow.objects.filter(user=request.user) if request.user.is_authenticated else []
    context = {
        "books": books,
        "categories": categories,
        "search": search,
        "selected_category": category,
        "my_borrows": my_borrows
    }
    return render(request, "home.html", context)







def book_detail(request, book_id):
    book = Book.objects.get(id=book_id)
    copies = BookCopy.objects.filter(book=book, is_available=True)
    return render(request, "book_detail.html", {"book": book,"copies": copies})







def is_moderator(user):
    return (user.is_superuser or user.is_staff or user.groups.filter(name="Модератор").exists())







@login_required
def moderator(request):
    if not is_moderator(request.user):
        return redirect("home")
    borrows = Borrow.objects.all()
    return render(request, "moderator.html", {"borrows": borrows})






@login_required
def approve_borrow(request, borrow_id):
    if not is_moderator(request.user):
        return redirect("home")
    if request.method == "POST":
        borrow = Borrow.objects.get(id=borrow_id)
        if borrow.status == "pending" and borrow.book_copy.is_available:
            borrow.status = "approved"
            borrow.book_copy.is_available = False
            borrow.book_copy.save()
            borrow.save()
    return redirect("moderator")







@login_required
def reject_borrow(request, borrow_id):
    if not is_moderator(request.user):
        return redirect("home")
    if request.method == "POST":
        borrow = Borrow.objects.get(id=borrow_id)
        if borrow.status == "pending":
            borrow.status = "rejected"
            borrow.save()
    return redirect("moderator")






@login_required
def return_borrow(request, borrow_id):
    if not is_moderator(request.user):
        return redirect("home")
    if request.method == "POST":
        borrow = Borrow.objects.get(id=borrow_id)
        if borrow.status == "return_requested":
            borrow.status = "returned"
            borrow.book_copy.is_available = True
            borrow.book_copy.save()
            borrow.save()
    return redirect("moderator")






@login_required
def profile(request):
    borrows = Borrow.objects.filter(user=request.user)
    context = {
        "my_borrows": borrows,
        "approved_borrows": borrows.filter(status="approved").count(),
        "pending_borrows": borrows.filter(status="pending").count(),
        "returned_borrows": borrows.filter(status="returned").count(),
        "user_profile": Profile.objects.get_or_create(user=request.user)[0]
    }
    return render(request, "profile.html", context)
