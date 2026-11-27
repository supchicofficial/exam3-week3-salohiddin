from django.contrib import admin
from .models import *


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'author', 'category')
    search_fields = ('title', 'author')
    list_filter = ('category',)


@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = ('id', 'book', 'is_available')
    list_filter = ('is_available',)


@admin.register(Borrow)
class BorrowAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'book_copy', 'status', 'requested_at', 'due_date')
    list_filter = ('status', 'requested_at')
    search_fields = ('user__username', 'book_copy__book__title')


admin.site.register(EmailConfirm)