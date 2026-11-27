from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.crypto import get_random_string
from django.utils import timezone
from .models import *




def has_library_role(user):
    return user.is_superuser or user.groups.filter(
        name__in=["Модератор", "Администратор"]).exists()





def home(request):
    search, category = request.GET.get("q", "").strip(), request.GET.get("category", "")
    books = Book.objects.select_related("category").prefetch_related(Prefetch("bookcopy_set", queryset=BookCopy.objects.filter(is_available=True).exclude(borrow__status__in=["pending", "approved"]), to_attr="available_copies"))
    if search: books = books.filter(Q(title__icontains=search) | Q(author__icontains=search) | Q(description__icontains=search))
    if category.isdigit(): books = books.filter(category_id=category)
    for book in books: book.available_count = len(book.available_copies)
    moderator = request.user.is_authenticated and has_library_role(request.user)
    return render(request, "home.html", {"books": books, "categories": Category.objects.order_by("name"), "selected_category": category, "search": search, "today": timezone.localdate(), "borrows": Borrow.objects.filter(user=request.user).select_related("book_copy__book").order_by("-requested_at") if request.user.is_authenticated else [], "moderator_requests": Borrow.objects.filter(status__in=["pending", "approved", "return_requested"]).select_related("user", "book_copy__book").order_by("requested_at") if moderator else [], "is_moderator": moderator})






def book_detail(request, book_id):
    book = get_object_or_404(Book.objects.select_related("category"), id=book_id)
    copies = BookCopy.objects.filter(book=book, is_available=True).exclude(borrow__status__in=["pending", "approved"])
    return render(request, "book_detail.html", {"book": book,"available_copies": list(copies),})





@login_required
def request_borrow(request, copy_id):
    if request.method == "POST":
        copy = BookCopy.objects.filter(id=copy_id, is_available=True).first()
        active = Borrow.objects.filter(book_copy=copy, status__in=["pending", "approved"]).exists() if copy else True
        if active:
            messages.error(request, "Эта книга сейчас недоступна.")
        else:
            Borrow.objects.create(user=request.user, book_copy=copy)
            messages.success(request, "Заявка отправлена модератору.")
    return redirect("home")





@login_required
def request_return(request, borrow_id):
    if request.method == "POST":
        borrow = Borrow.objects.filter(
            id=borrow_id, user=request.user, status="approved").first()
        if borrow:
            borrow.status = "return_requested"
            borrow.save(update_fields=["status"])
            messages.success(request, "Сообщили модератору о возврате книги.")
        else:
            messages.error(request, "Эту книгу нельзя отметить как сданную.")
    return redirect("home")





@login_required
def borrow_action(request, borrow_id, action):
    if request.method != "POST": return redirect("home")
    if not has_library_role(request.user): messages.error(request, "Это действие доступно только модератору."); return redirect("home")
    borrow = get_object_or_404(Borrow.objects.select_related("book_copy"), id=borrow_id)
    actions = {"approve": ("pending", "approved", "Выдача одобрена. Срок возврата — 14 дней."),"reject": ("pending", "rejected", "Заявка отклонена."),"return": ("return_requested", "returned", "Возврат подтверждён.")}
    expected, status, message = actions.get(action, (None, None, None))
    if status is None or borrow.status != expected: messages.error(request, "Для этой заявки действие недоступно."); return redirect("home")
    if action == "approve" and not borrow.book_copy.is_available: messages.error(request, "Экземпляр книги уже выдан."); return redirect("home")
    if action == "approve": borrow.borrowed_at = timezone.now(); borrow.due_date = timezone.localdate() + timedelta(days=14)
    elif action == "return":
        borrow.returned_at = timezone.now()
    if action != "reject":
        borrow.book_copy.is_available = action == "return"; borrow.book_copy.save(update_fields=["is_available"])
    borrow.status = status; borrow.save()
    messages.success(request, message)
    return redirect("home")




def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")
    error = ""
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("home")
        account = User.objects.filter(username=username).first()
        if account and not account.is_active:
            error = "Сначала подтвердите почту по коду из письма."
        else:
            error = "Неверный логин или пароль."
    return render(request, "login.html", {"error": error})




def logout_view(request):
    if request.method == "POST":
        logout(request)
    return redirect("home")




def registration(request):
    if request.method == "POST":
        username, email, password = (
            request.POST.get("username", "").strip(),
            request.POST.get("email", "").strip(),
            request.POST.get("password", ""),
        )
        user = User.objects.filter(username=username).first()
        if not all((username, email, password)):
            messages.error(request, "Заполните все поля.")
        elif user and user.is_active:
            messages.error(request, "Такой логин уже существует.")
        elif not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
            messages.error(request, "Отправка почты не настроена.")
        else:
            user, _ = User.objects.update_or_create(username=username, defaults={
                "email": email, "password": make_password(password), "is_active": False})
            code = get_random_string(6, allowed_chars="0123456789")
            EmailConfirm.objects.update_or_create(user=user, defaults={"code": code})
            if send_mail("Код подтверждения школьной библиотеки",
                         f"Ваш код подтверждения: {code}",
                         settings.DEFAULT_FROM_EMAIL, [email]):
                request.session["registration_username"] = username
                return redirect("confirm_email")
            messages.error(request, "Не удалось отправить письмо.")
    return render(request, "registration.html")






def confirm_email(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        code = request.POST.get("code", "").strip()
        user = User.objects.filter(username=username).first()
        confirmation = EmailConfirm.objects.filter(user=user).first() if user else None
        if confirmation and code.isdigit() and len(code) == 6 and confirmation.code == code:
            user.is_active = True
            user.save()
            confirmation.delete()
            login(request, user)
            request.session.pop("registration_username", None)
            messages.success(request, "Почта подтверждена. Добро пожаловать!")
            return redirect("home")
        messages.error(request, "Неправильный логин или код")
    return render(request,"confirm_email.html",{"username": request.session.get("registration_username", "")})