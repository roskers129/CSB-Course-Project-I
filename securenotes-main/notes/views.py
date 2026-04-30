from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import connection
from django.http import HttpResponse, HttpResponseForbidden
from .models import Note
import logging

logger = logging.getLogger(__name__)


# FLAW A02:2021 – Cryptographic Failures
def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        # FLAW A02: Storing password
        user = User(username=username)
        # FIX A02: Use user.set_password(password) instead of the two lines below
        user.password = password  # FLAW: stores raw plaintext
        user.save()

        return redirect('login')
    return render(request, 'notes/register.html')



# FLAW A07:2021 – Identification and Authentication Failures
def login_view(request):
    error = None
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        try:
            user = User.objects.get(username=username)
            if user.password == password:  # FLAW A02: plaintext compare
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                return redirect('notes_list')
            else:
                error = 'Invalid credentials'
        except User.DoesNotExist:
            error = 'Invalid credentials'

        # FLAW A07: No rate limiting
        # FIX A07: Use django-axes or django-ratelimit

    return render(request, 'notes/login.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('login')



# FLAW A03:2021 – Injection
def notes_list(request):
    if not request.user.is_authenticated:
        return redirect('login')

    query = request.GET.get('q', '')
    notes = []

    if query:
        # FLAW A03: SQL Injection
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, title, content FROM notes_note WHERE title LIKE '%" + query + "%'"
            )
            rows = cursor.fetchall()
            notes = [{'id': r[0], 'title': r[1], 'content': r[2]} for r in rows]

        # FIX A03: Use parameterized queries:
        # cursor.execute(
        #     "SELECT id, title, content FROM notes_note WHERE title LIKE %s",
        #     ['%' + query + '%']
        # )

    else:
        notes = Note.objects.filter(owner=request.user)

    return render(request, 'notes/list.html', {'notes': notes, 'query': query})



# FLAW A01:2021 – Broken Access Control
def note_detail(request, note_id):
    if not request.user.is_authenticated:
        return redirect('login')

    # FLAW A01: Any logged-in user can view any note by changing the ID in the URL
    note = get_object_or_404(Note, id=note_id)

    # FIX A01: Check ownership:
    # note = get_object_or_404(Note, id=note_id, owner=request.user)

    return render(request, 'notes/detail.html', {'note': note})

def create_note(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.method == 'POST':
        Note.objects.create(
            owner=request.user,
            title=request.POST['title'],
            content=request.POST['content']
        )
        return redirect('notes_list')
    return render(request, 'notes/create.html')