from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.http import JsonResponse
from .models import MonitoredFolder, FileMetadata
import os
from django.conf import settings
import math
from django.core.paginator import Paginator
from django.http import JsonResponse


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Selamat datang, {username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Username atau password salah!')

    return render(request, 'files/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, 'Anda telah logout.')
    return redirect('login')

@login_required
def dashboard(request):
    folders = MonitoredFolder.objects.filter(user=request.user, is_active=True)

    # Hitung total files
    total_files = 0
    for folder in folders:
        total_files += folder.get_files_count()

    context = {
        'folders': folders,
        'total_files': total_files
    }
    return render(request, 'files/dashboard.html', context)

# Views untuk folder management (akan dilengkapi di phase 3)
@login_required
def folder_list(request):
    return render(request, 'files/folder_list.html')

@login_required
def folder_add(request):
    return render(request, 'files/folder_add.html')

@login_required
def folder_delete(request, folder_id):
    return redirect('folder_list')

@login_required
def browse_folder(request, folder_id):
    folder = get_object_or_404(MonitoredFolder, id=folder_id, user=request.user)
    return render(request, 'files/browse.html', {'folder': folder})

def api_files(request, folder_id):
    """API endpoint untuk infinite scroll"""
    folder = get_object_or_404(MonitoredFolder, id=folder_id, user=request.user)

    # Get parameters
    page = int(request.GET.get('page', 1))
    search_query = request.GET.get('search', '').lower()
    page_size = 50  # Files per page

    try:
        files = []
        if os.path.exists(folder.path) and os.path.isdir(folder.path):
            # Get all files
            all_files = []
            for filename in os.listdir(folder.path):
                filepath = os.path.join(folder.path, filename)
                if os.path.isfile(filepath):
                    stat = os.stat(filepath)
                    all_files.append({
                        'name': filename,
                        'path': filepath,
                        'size': stat.st_size,
                        'modified': stat.st_mtime,
                        'type': os.path.splitext(filename)[1].lower()
                    })

            # Apply search filter
            if search_query:
                filtered_files = [
                    f for f in all_files
                    if search_query in f['name'].lower() or search_query in f['type'].lower()
                ]
            else:
                filtered_files = all_files

            # Sort by modified date (newest first)
            filtered_files.sort(key=lambda x: x['modified'], reverse=True)

            # Pagination
            total_files = len(filtered_files)
            total_pages = math.ceil(total_files / page_size)

            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size

            files = filtered_files[start_idx:end_idx]

            has_more = end_idx < total_files

        else:
            has_more = False

        return JsonResponse({
            'files': files,
            'has_more': has_more,
            'total_files': len(files),
            'current_page': page
        })

    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'files': [],
            'has_more': False
        }, status=500)

def api_search(request):
    """API endpoint untuk global search"""
    if not request.user.is_authenticated:
        return JsonResponse({'results': []})

    search_query = request.GET.get('q', '').lower()
    if not search_query or len(search_query) < 2:
        return JsonResponse({'results': []})

    try:
        results = []
        user_folders = MonitoredFolder.objects.filter(user=request.user, is_active=True)

        for folder in user_folders:
            if os.path.exists(folder.path) and os.path.isdir(folder.path):
                try:
                    for filename in os.listdir(folder.path):
                        filepath = os.path.join(folder.path, filename)
                        if os.path.isfile(filepath) and search_query in filename.lower():
                            stat = os.stat(filepath)
                            results.append({
                                'name': filename,
                                'path': filepath,
                                'folder_name': folder.name,
                                'size': stat.st_size,
                                'modified': stat.st_mtime,
                                'type': os.path.splitext(filename)[1].lower()
                            })
                except (PermissionError, OSError):
                    continue

        # Limit results
        results = results[:100]

        return JsonResponse({
            'results': results,
            'count': len(results)
        })

    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'results': []
        }, status=500)

@login_required
def folder_list(request):
    folders = MonitoredFolder.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'files/folder_list.html', {'folders': folders})

@login_required
def folder_add(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        path = request.POST.get('path')

        # Validasi input
        if not name or not path:
            messages.error(request, 'Nama dan path folder harus diisi!')
            return render(request, 'files/folder_add.html')

        # Validasi path exists
        if not os.path.exists(path):
            messages.error(request, 'Folder tidak ditemukan! Pastikan path benar.')
            return render(request, 'files/folder_add.html')

        # Validasi bukan file
        if not os.path.isdir(path):
            messages.error(request, 'Path harus menunjuk ke folder, bukan file!')
            return render(request, 'files/folder_add.html')

        # Cek duplikat path untuk user yang sama
        if MonitoredFolder.objects.filter(user=request.user, path=path).exists():
            messages.error(request, 'Folder ini sudah ditambahkan sebelumnya!')
            return render(request, 'files/folder_add.html')

        try:
            # Buat folder baru
            folder = MonitoredFolder.objects.create(
                user=request.user,
                name=name,
                path=path
            )
            messages.success(request, f'Folder "{name}" berhasil ditambahkan!')
            return redirect('folder_list')

        except Exception as e:
            messages.error(request, f'Terjadi error: {str(e)}')

    return render(request, 'files/folder_add.html')

@login_required
def folder_delete(request, folder_id):
    folder = get_object_or_404(MonitoredFolder, id=folder_id, user=request.user)

    if request.method == 'POST':
        folder_name = folder.name
        folder.delete()
        messages.success(request, f'Folder "{folder_name}" berhasil dihapus!')
        return redirect('folder_list')

    # Jika bukan POST, redirect ke folder list
    return redirect('folder_list')

@login_required
def browse_folder(request, folder_id):
    folder = get_object_or_404(MonitoredFolder, id=folder_id, user=request.user)

    # Scan files in folder
    files = []
    try:
        if os.path.exists(folder.path):
            for filename in os.listdir(folder.path):
                filepath = os.path.join(folder.path, filename)
                if os.path.isfile(filepath):
                    stat = os.stat(filepath)
                    files.append({
                        'name': filename,
                        'path': filepath,
                        'size': stat.st_size,
                        'modified': stat.st_mtime,
                        'type': os.path.splitext(filename)[1].lower()
                    })
    except Exception as e:
        messages.error(request, f'Error membaca folder: {str(e)}')

    context = {
        'folder': folder,
        'files': files[:50]  # Limit untuk preview
    }
    return render(request, 'files/browse.html', context)

@login_required
def browse_folder(request, folder_id):
    folder = get_object_or_404(MonitoredFolder, id=folder_id, user=request.user)
    return render(request, 'files/browse.html', {'folder': folder})

def api_files(request, folder_id):
    """API endpoint untuk infinite scroll"""
    folder = get_object_or_404(MonitoredFolder, id=folder_id, user=request.user)

    # Get parameters
    page = int(request.GET.get('page', 1))
    search_query = request.GET.get('search', '').lower()
    page_size = 50  # Files per page

    try:
        files = []
        if os.path.exists(folder.path) and os.path.isdir(folder.path):
            # Get all files
            all_files = []
            for filename in os.listdir(folder.path):
                filepath = os.path.join(folder.path, filename)
                if os.path.isfile(filepath):
                    stat = os.stat(filepath)
                    all_files.append({
                        'name': filename,
                        'path': filepath,
                        'size': stat.st_size,
                        'modified': stat.st_mtime,
                        'type': os.path.splitext(filename)[1].lower()
                    })

            # Apply search filter
            if search_query:
                filtered_files = [
                    f for f in all_files
                    if search_query in f['name'].lower() or search_query in f['type'].lower()
                ]
            else:
                filtered_files = all_files

            # Sort by modified date (newest first)
            filtered_files.sort(key=lambda x: x['modified'], reverse=True)

            # Pagination
            total_files = len(filtered_files)
            total_pages = math.ceil(total_files / page_size)

            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size

            files = filtered_files[start_idx:end_idx]

            has_more = end_idx < total_files

        else:
            has_more = False

        return JsonResponse({
            'files': files,
            'has_more': has_more,
            'total_files': len(files),
            'current_page': page
        })

    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'files': [],
            'has_more': False
        }, status=500)

def api_search(request):
    """API endpoint untuk global search"""
    if not request.user.is_authenticated:
        return JsonResponse({'results': []})

    search_query = request.GET.get('q', '').lower()
    if not search_query or len(search_query) < 2:
        return JsonResponse({'results': []})

    try:
        results = []
        user_folders = MonitoredFolder.objects.filter(user=request.user, is_active=True)

        for folder in user_folders:
            if os.path.exists(folder.path) and os.path.isdir(folder.path):
                try:
                    for filename in os.listdir(folder.path):
                        filepath = os.path.join(folder.path, filename)
                        if os.path.isfile(filepath) and search_query in filename.lower():
                            stat = os.stat(filepath)
                            results.append({
                                'name': filename,
                                'path': filepath,
                                'folder_name': folder.name,
                                'size': stat.st_size,
                                'modified': stat.st_mtime,
                                'type': os.path.splitext(filename)[1].lower()
                            })
                except (PermissionError, OSError):
                    continue

        # Limit results
        results = results[:100]

        return JsonResponse({
            'results': results,
            'count': len(results)
        })

    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'results': []
        }, status=500)
def offline_view(request):
    return render(request, 'files/offline.html')
