from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Sum, Q
from django.utils import timezone
from datetime import datetime, timedelta
import calendar
import traceback

from .models import Supplier, Transaction
from .forms import SignUpForm, SupplierForm, TransactionForm, PaymentForm


def signup_view(request):
    try:
        if request.user.is_authenticated:
            return redirect('dashboard')
        
        if request.method == 'POST':
            form = SignUpForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, 'Account created successfully! Please login.')
                return redirect('index')
        else:
            form = SignUpForm()
        
        return render(request, 'core/signup.html', {'form': form})
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in signup_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <h2>Full Traceback:</h2>
        <pre>{traceback.format_exc()}</pre>
        """)


def login_view(request):
    try:
        if request.user.is_authenticated:
            return redirect('dashboard')
        
        if request.method == 'POST':
            username = request.POST.get('username')
            password = request.POST.get('password')
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
        
        return render(request, 'core/index.html')
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in login_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <h2>Full Traceback:</h2>
        <pre>{traceback.format_exc()}</pre>
        """)


def logout_view(request):
    try:
        logout(request)
        return redirect('index')
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in logout_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


def forgot_password_view(request):
    try:
        if request.method == 'POST':
            username = request.POST.get('username')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')
            
            if new_password != confirm_password:
                messages.error(request, 'Passwords do not match.')
                return render(request, 'core/forgot_password.html')
            
            try:
                user = User.objects.get(username=username)
                user.set_password(new_password)
                user.save()
                messages.success(request, 'Password reset successfully! Please login.')
                return redirect('index')
            except User.DoesNotExist:
                messages.error(request, 'Username not found.')
        
        return render(request, 'core/forgot_password.html')
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in forgot_password_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def dashboard_view(request):
    try:
        # Calculate total outstanding balance
        total_outstanding = Supplier.objects.filter(
            created_by=request.user
        ).aggregate(
            total=Sum('transaction__amount')
        )['total'] or 0
        
        # Get payments made this month
        current_month = timezone.now().month
        current_year = timezone.now().year
        monthly_payments = Transaction.objects.filter(
            created_by=request.user,
            transaction_type='payment',
            date__month=current_month,
            date__year=current_year
        )
        
        total_monthly_payments = monthly_payments.aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        # Get active suppliers count
        active_suppliers_count = Supplier.objects.filter(
            created_by=request.user,
            status='active'
        ).count()
        
        # Get recent transactions for rotation
        recent_transactions = Transaction.objects.filter(
            created_by=request.user
        ).select_related('supplier')[:10]
        
        context = {
            'total_outstanding': total_outstanding,
            'monthly_payments_total': total_monthly_payments,
            'monthly_payments_list': monthly_payments[:5],
            'active_suppliers_count': active_suppliers_count,
            'recent_transactions': recent_transactions,
            'current_month_name': calendar.month_name[current_month],
            'current_month_num': current_month,
        }
        
        return render(request, 'core/dashboard.html', context)
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in dashboard_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def suppliers_view(request):
    try:
        filter_type = request.GET.get('filter', 'all')
        search_query = request.GET.get('search', '')
        
        suppliers = Supplier.objects.filter(created_by=request.user)
        
        if filter_type == 'active':
            suppliers = suppliers.filter(status='active')
        elif filter_type == 'owed':
            suppliers = [s for s in suppliers if s.balance_owed > 0]
        
        if search_query:
            suppliers = suppliers.filter(name__icontains=search_query)
        
        if filter_type == 'owed':
            suppliers_list = suppliers
        else:
            suppliers_list = list(suppliers)
        
        context = {
            'suppliers': suppliers_list,
            'filter_type': filter_type,
            'search_query': search_query,
        }
        
        return render(request, 'core/suppliers.html', context)
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in suppliers_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def add_supplier_view(request):
    try:
        if request.method == 'POST':
            form = SupplierForm(request.POST)
            if form.is_valid():
                supplier = form.save(commit=False)
                supplier.created_by = request.user
                supplier.save()
                messages.success(request, 'Supplier added successfully!')
                return redirect('suppliers')
        else:
            form = SupplierForm()
        
        return render(request, 'core/supplier_form.html', {'form': form, 'action': 'Add'})
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in add_supplier_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def edit_supplier_view(request, pk):
    try:
        supplier = get_object_or_404(Supplier, pk=pk, created_by=request.user)
        
        if request.method == 'POST':
            form = SupplierForm(request.POST, instance=supplier)
            if form.is_valid():
                form.save()
                messages.success(request, 'Supplier updated successfully!')
                return redirect('suppliers')
        else:
            form = SupplierForm(instance=supplier)
        
        return render(request, 'core/supplier_form.html', {
            'form': form, 
            'action': 'Edit',
            'supplier': supplier
        })
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in edit_supplier_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def delete_supplier_view(request, pk):
    try:
        supplier = get_object_or_404(Supplier, pk=pk, created_by=request.user)
        
        if request.method == 'POST':
            supplier.delete()
            messages.success(request, 'Supplier deleted successfully!')
            return redirect('suppliers')
        
        return render(request, 'core/supplier_confirm_delete.html', {'supplier': supplier})
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in delete_supplier_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def transactions_view(request):
    try:
        filter_type = request.GET.get('type', 'all')
        month_filter = request.GET.get('month', 'all')
        search_query = request.GET.get('search', '')
        
        transactions = Transaction.objects.filter(created_by=request.user)
        
        if filter_type in ['payment', 'purchase']:
            transactions = transactions.filter(transaction_type=filter_type)
        
        if month_filter != 'all':
            try:
                month_num = int(month_filter)
                current_year = timezone.now().year
                transactions = transactions.filter(date__month=month_num, date__year=current_year)
            except ValueError:
                pass
        
        if search_query:
            transactions = transactions.filter(supplier__name__icontains=search_query)
        
        months = [(i, calendar.month_name[i]) for i in range(1, 13)]
        
        context = {
            'transactions': transactions,
            'filter_type': filter_type,
            'month_filter': month_filter,
            'search_query': search_query,
            'months': months,
        }
        
        return render(request, 'core/transactions.html', context)
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in transactions_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def add_transaction_view(request):
    try:
        if request.method == 'POST':
            form = TransactionForm(request.POST)
            if form.is_valid():
                transaction = form.save(commit=False)
                transaction.created_by = request.user
                transaction.save()
                messages.success(request, 'Transaction recorded successfully!')
                return redirect('transactions')
        else:
            form = TransactionForm()
        
        suppliers_with_balance = Supplier.objects.filter(created_by=request.user)
        suppliers_with_balance_ids = [s.id for s in suppliers_with_balance if s.balance_owed > 0]
        
        context = {
            'form': form,
            'suppliers_with_balance': suppliers_with_balance_ids,
        }
        
        return render(request, 'core/transaction_form.html', context)
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in add_transaction_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def delete_transaction_view(request, pk):
    try:
        transaction = get_object_or_404(Transaction, pk=pk, created_by=request.user)
        
        if request.method == 'POST':
            transaction.delete()
            messages.success(request, 'Transaction deleted successfully!')
            return redirect('transactions')
        
        return render(request, 'core/transaction_confirm_delete.html', {'transaction': transaction})
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in delete_transaction_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def balances_view(request):
    try:
        sort_by = request.GET.get('sort', 'date_added')
        
        suppliers = Supplier.objects.filter(created_by=request.user)
        
        supplier_balances = []
        for supplier in suppliers:
            balance_data = {
                'supplier': supplier,
                'item': supplier.item_supplied,
                'total_purchase': supplier.total_purchases,
                'total_paid': supplier.total_paid,
                'balance_owed': supplier.balance_owed,
            }
            supplier_balances.append(balance_data)
        
        if sort_by == 'oldest':
            supplier_balances.sort(key=lambda x: x['supplier'].date_added)
        elif sort_by == 'newest':
            supplier_balances.sort(key=lambda x: x['supplier'].date_added, reverse=True)
        elif sort_by == 'az':
            supplier_balances.sort(key=lambda x: x['supplier'].name.lower())
        elif sort_by == 'za':
            supplier_balances.sort(key=lambda x: x['supplier'].name.lower(), reverse=True)
        elif sort_by == 'highest':
            supplier_balances.sort(key=lambda x: x['balance_owed'], reverse=True)
        elif sort_by == 'lowest':
            supplier_balances.sort(key=lambda x: x['balance_owed'])
        else:
            supplier_balances.sort(key=lambda x: x['supplier'].date_added, reverse=True)
        
        total_outstanding = sum(b['balance_owed'] for b in supplier_balances)
        
        context = {
            'supplier_balances': supplier_balances,
            'sort_by': sort_by,
            'total_outstanding': total_outstanding,
        }
        
        return render(request, 'core/balances.html', context)
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in balances_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def quick_payment_view(request, supplier_id):
    try:
        supplier = get_object_or_404(Supplier, pk=supplier_id, created_by=request.user)
        
        if request.method == 'POST':
            form = PaymentForm(request.POST, supplier=supplier)
            if form.is_valid():
                transaction = form.save(commit=False)
                transaction.created_by = request.user
                transaction.transaction_type = 'payment'
                transaction.save()
                messages.success(request, f'Payment recorded for {supplier.name}!')
                return redirect('balances')
        else:
            form = PaymentForm(supplier=supplier)
        
        context = {
            'form': form,
            'supplier': supplier,
            'balance_owed': supplier.balance_owed,
        }
        
        return render(request, 'core/quick_payment.html', context)
    except Exception as e:
        return HttpResponse(f"""
        <h1>ERROR in quick_payment_view</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <pre>{traceback.format_exc()}</pre>
        """)


@login_required
def get_supplier_balance(request, supplier_id):
    try:
        supplier = get_object_or_404(Supplier, pk=supplier_id, created_by=request.user)
        return JsonResponse({
            'balance_owed': float(supplier.balance_owed),
            'item_supplied': supplier.item_supplied
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def get_suppliers_for_transaction(request):
    try:
        transaction_type = request.GET.get('type', 'purchase')
        
        if transaction_type == 'payment':
            suppliers = Supplier.objects.filter(created_by=request.user, status='active')
            suppliers = [s for s in suppliers if s.balance_owed > 0]
        else:
            suppliers = Supplier.objects.filter(created_by=request.user, status='active')
        
        data = [{
            'id': s.id,
            'name': s.name,
            'balance_owed': float(s.balance_owed),
            'item_supplied': s.item_supplied
        } for s in suppliers]
        
        return JsonResponse({'suppliers': data})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)