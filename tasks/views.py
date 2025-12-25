from django.shortcuts import render, redirect, get_object_or_404
from .models import Task, Category
from .forms import TaskForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.contrib import messages
import csv
import io
import openpyxl

# PDF support: try to import PyPDF2
try:
    from PyPDF2 import PdfReader
    _HAS_PYPDF2 = True
except Exception:
    PdfReader = None
    _HAS_PYPDF2 = False

# ------------------ CRUD ------------------
@login_required
def task_list(request):
    tasks = Task.objects.filter(user=request.user)
    return render(request, 'tasks/list.html', {'tasks': tasks})

@login_required
def task_create(request):
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            return redirect('task_list')
    else:
        form = TaskForm()
    return render(request, 'tasks/form.html', {'form': form})

@login_required
def task_edit(request, id):
    task = get_object_or_404(Task, id=id, user=request.user)
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            return redirect('task_list')
    else:
        form = TaskForm(instance=task)
    return render(request, 'tasks/form.html', {'form': form, 'task': task})

@login_required
def task_delete(request, id):
    task = get_object_or_404(Task, id=id, user=request.user)
    task.delete()
    return redirect('task_list')

# ------------------ Авторизация ------------------
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('task_list')
        else:
            return render(request, 'tasks/login.html', {'error': 'Неверный логин или пароль'})
    return render(request, 'tasks/login.html')

def user_logout(request):
    logout(request)
    return redirect('login')

def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        if User.objects.filter(username=username).exists():
            return render(request, 'tasks/register.html', {'error': 'Пользователь уже существует'})
        User.objects.create_user(username=username, password=password)
        return redirect('login')
    return render(request, 'tasks/register.html')

# ------------------ Экспорт ------------------
@login_required
def export_excel(request):
    # Fallback to CSV for simplicity (Excel can open CSV files)
    tasks = Task.objects.filter(user=request.user)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Название', 'Статус', 'Категория'])
    for t in tasks:
        writer.writerow([t.title, t.status, t.category.name if t.category else ''])
    response = HttpResponse(output.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=tasks.csv'
    return response

@login_required
def export_pdf(request):
    try:
        from reportlab.pdfgen import canvas
    except Exception:
        # Fallback to plain text if reportlab not installed
        tasks = Task.objects.filter(user=request.user)
        s = '\n'.join(f"{t.title} | {t.status} | {t.category.name if t.category else ''}" for t in tasks)
        response = HttpResponse(s, content_type='text/plain')
        response['Content-Disposition'] = 'attachment; filename="tasks.txt"'
        return response

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="tasks.pdf"'
    p = canvas.Canvas(response)
    y = 800
    for t in Task.objects.filter(user=request.user):
        p.drawString(50, y, f"{t.title} | {t.status} | {t.category.name if t.category else ''}")
        y -= 20
        if y < 50:
            p.showPage()
            y = 800
    p.showPage()
    p.save()
    return response


@login_required
def export_task_excel(request, id):
    task = get_object_or_404(Task, id=id, user=request.user)
    try:
        from openpyxl import Workbook
        out = io.BytesIO()
        wb = Workbook()
        ws = wb.active
        ws.append(['Название', 'Описание', 'Статус', 'Категория', 'Дата создания'])
        status_map = {
            Task.STATUS_NEW: 'Новая',
            Task.STATUS_IN_PROGRESS: 'В процессе',
            Task.STATUS_DONE: 'Завершена',
        }
        created_at = ''
        if getattr(task, 'created_at', None):
            created_at = task.created_at.strftime('%Y-%m-%d %H:%M')
        ws.append([task.title, task.description or '', status_map.get(task.status, task.status), task.category.name if task.category else '', created_at])
        wb.save(out)
        out.seek(0)
        response = HttpResponse(out.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename=task_{task.id}.xlsx'
        return response
    except Exception:
        s = f"Название,Описание,Статус,Категория,Дата создания\n{task.title},{task.description or ''},{task.status},{task.category.name if task.category else ''},{created_at}"
        response = HttpResponse(s, content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename=task_{task.id}.csv'
        return response


@login_required
def export_task_pdf(request, id):
    task = get_object_or_404(Task, id=id, user=request.user)
    try:
        from reportlab.pdfgen import canvas
        out = io.BytesIO()
        p = canvas.Canvas(out)
        y = 800
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, y, f"Задача: {task.title}")
        y -= 30
        p.setFont("Helvetica", 12)
        p.drawString(50, y, f"Описание: {task.description or ''}")
        y -= 20
        status_label = 'Новая' if task.status == Task.STATUS_NEW else 'В процессе' if task.status == Task.STATUS_IN_PROGRESS else 'Завершена' if task.status == Task.STATUS_DONE else task.status
        p.drawString(50, y, f"Статус: {status_label}")
        y -= 20
        p.drawString(50, y, f"Категория: {task.category.name if task.category else 'Без категории'}")
        y -= 20
        if getattr(task, 'created_at', None):
            p.drawString(50, y, f"Создано: {task.created_at.strftime('%Y-%m-%d %H:%M')}")
        p.showPage()
        p.save()
        out.seek(0)
        response = HttpResponse(out.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename=task_{task.id}.pdf'
        return response
    except Exception:
        s = f"Задача: {task.title}\nОписание: {task.description or ''}\nСтатус: {task.status}\nКатегория: {task.category.name if task.category else ''}"
        response = HttpResponse(s, content_type='text/plain')
        response['Content-Disposition'] = f'attachment; filename=task_{task.id}.txt'
        return response


@login_required
def import_excel(request):
    if request.method != 'POST':
        messages.error(request, 'GET not allowed for import.')
        return redirect('task_list')
    f = request.FILES.get('file')
    if not f:
        messages.error(request, 'Файл не загружен.')
        return redirect('task_list')
    try:
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        sheet = wb.active
    except Exception as e:
        messages.error(request, f'Ошибка чтения Excel: {e}')
        return redirect('task_list')
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        messages.error(request, 'Файл пуст.')
        return redirect('task_list')
    headers = [str(x).strip().lower() if x else '' for x in rows[0]]
    # find columns
    def find_col(names):
        for n in names:
            if n in headers:
                return headers.index(n)
        return None
    title_col = find_col(['название','title','name'])
    status_col = find_col(['статус','status'])
    category_col = find_col(['категория','category'])
    created = 0
    for r in rows[1:]:
        title = r[title_col] if title_col is not None else None
        status = r[status_col] if status_col is not None else None
        catname = r[category_col] if category_col is not None else None
        if not title:
            continue
        title = str(title).strip()
        status = str(status).strip() if status else ''
        # map status rus/en
        st = status.lower()
        if st in ('новая','new'):
            st_code = Task.STATUS_NEW
        elif st in ('в процессе','in_progress','in progress'):
            st_code = Task.STATUS_IN_PROGRESS
        elif st in ('завершена','done'):
            st_code = Task.STATUS_DONE
        else:
            st_code = Task.STATUS_NEW
        category_obj = None
        if catname:
            catname = str(catname).strip()
            category_obj, _ = Category.objects.get_or_create(name=catname)
        Task.objects.create(title=title[:200], description='', status=st_code, category=category_obj, user=request.user)
        created += 1
    messages.success(request, f'Импортировано задач: {created}')
    return redirect('task_list')


@login_required
def import_pdf(request):
    if request.method != 'POST':
        messages.error(request, 'GET not allowed for import.')
        return redirect('task_list')
    if not _HAS_PYPDF2:
        messages.error(request, 'PyPDF2 не установлен на сервере. Установите его: pip install PyPDF2')
        return redirect('task_list')
    f = request.FILES.get('file')
    if not f:
        messages.error(request, 'Файл не загружен.')
        return redirect('task_list')
    try:
        reader = PdfReader(f)
        text = []
        for p in reader.pages:
            t = p.extract_text()
            if t:
                text.append(t)
        content = '\n'.join(text)
    except Exception as e:
        messages.error(request, f'Ошибка чтения PDF: {e}')
        return redirect('task_list')
    # parse lines looking for 'title | status | category' or CSV-like
    created = 0
    for line in content.splitlines():
        if '|' in line:
            parts = [p.strip() for p in line.split('|')]
        else:
            parts = [p.strip() for p in line.split(',')]
        if not parts:
            continue
        title = parts[0]
        status = parts[1] if len(parts) > 1 else ''
        catname = parts[2] if len(parts) > 2 else ''
        if not title:
            continue
        st = status.lower()
        if st in ('новая','new'):
            st_code = Task.STATUS_NEW
        elif st in ('в процессе','in_progress','in progress'):
            st_code = Task.STATUS_IN_PROGRESS
        elif st in ('завершена','done'):
            st_code = Task.STATUS_DONE
        else:
            st_code = Task.STATUS_NEW
        category_obj = None
        if catname:
            category_obj, _ = Category.objects.get_or_create(name=catname)
        Task.objects.create(title=title[:200], description='', status=st_code, category=category_obj, user=request.user)
        created += 1
    messages.success(request, f'Импортировано задач из PDF: {created}')
    return redirect('task_list')
