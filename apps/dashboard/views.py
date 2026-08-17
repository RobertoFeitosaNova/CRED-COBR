from __future__ import annotations

from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.permissions import filter_by_state_scope
from apps.collections.models import CollectionStatus
from apps.collections.services import update_status
from apps.companies.models import State
from apps.processing.services import calculate_indicators, consolidate_by_state, top_general_customers, top_groups
from apps.receivables.models import Receivable
from apps.reports.models import ReportExecution

from .forms import CollectionUpdateForm, PaymentAgreementForm, PaymentPromiseForm


@login_required
def home(request):
    receivables = filter_by_state_scope(Receivable.objects.select_related("company__state", "customer"), request.user)
    indicators = calculate_indicators(receivables, date.today())
    by_state = consolidate_by_state(receivables, date.today())
    return render(request, "dashboard/home.html", {"indicators": indicators, "by_state": by_state, "states": State.objects.all()})


@login_required
def state_dashboard(request, code: str):
    receivables = filter_by_state_scope(
        Receivable.objects.select_related("company__state", "customer__economic_group"), request.user
    ).filter(company__state__code=code.upper())
    indicators = calculate_indicators(receivables, date.today())
    context = {
        "state": get_object_or_404(State, code=code.upper()),
        "indicators": indicators,
        "groups": top_groups(receivables),
        "customers": top_general_customers(receivables),
    }
    return render(request, "dashboard/state.html", context)


@login_required
def receivable_list(request):
    queryset = filter_by_state_scope(
        Receivable.objects.select_related("company__state", "customer", "operator").prefetch_related("interactions"), request.user
    )
    search = request.GET.get("q", "").strip()
    state = request.GET.get("state", "").upper()
    band = request.GET.get("band", "")
    if search:
        queryset = queryset.filter(Q(title_number__icontains=search) | Q(customer__name__icontains=search) | Q(customer__identifier__icontains=search))
    if state:
        queryset = queryset.filter(company__state__code=state)
    if band:
        from apps.processing.services import classify_overdue_days, calculate_overdue_days
        ids = [item.pk for item in queryset if classify_overdue_days(calculate_overdue_days(item.due_date, date.today())).value == band]
        queryset = queryset.filter(pk__in=ids)
    page = Paginator(queryset.order_by("due_date"), 25).get_page(request.GET.get("page"))
    return render(request, "receivables/list.html", {"page": page, "states": State.objects.all(), "query": search, "selected_state": state, "selected_band": band})


@login_required
def receivable_detail(request, pk: int):
    queryset = filter_by_state_scope(Receivable.objects.select_related("company__state", "customer"), request.user)
    receivable = get_object_or_404(queryset, pk=pk)
    collection, _ = CollectionStatus.objects.get_or_create(receivable=receivable)
    form = CollectionUpdateForm(request.POST or None, instance=collection)
    promise_form = PaymentPromiseForm(request.POST or None)
    agreement_form = PaymentAgreementForm(request.POST or None)
    if request.method == "POST" and request.POST.get("action") == "promise":
        if promise_form.is_valid():
            from apps.collections.services import register_payment_promise
            register_payment_promise(receivable=receivable, user=request.user, **promise_form.cleaned_data)
            messages.success(request, "Promessa de pagamento registrada.")
            return redirect("receivable-detail", pk=pk)
    elif request.method == "POST" and request.POST.get("action") == "agreement":
        if agreement_form.is_valid():
            from apps.collections.services import create_agreement
            create_agreement(receivable=receivable, user=request.user, **agreement_form.cleaned_data)
            messages.success(request, "Acordo registrado com sucesso.")
            return redirect("receivable-detail", pk=pk)
    elif request.method == "POST":
        if form.is_valid():
            update_status(collection, user=request.user, **form.cleaned_data)
            messages.success(request, "Atualizacao registrada com sucesso.")
            return redirect("receivable-detail", pk=pk)
    return render(request, "receivables/detail.html", {"receivable": receivable, "collection": collection, "form": form, "promise_form": promise_form, "agreement_form": agreement_form})


@login_required
def report_list(request):
    reports = ReportExecution.objects.select_related("state").order_by("-created_at")
    if not request.user.is_superuser and request.user.role not in {"administrator", "manager", "auditor"}:
        reports = reports.filter(state__in=request.user.authorized_states.all()) | reports.filter(state__isnull=True)
    return render(request, "reports/list.html", {"reports": reports})


@login_required
def report_download(request, pk: int):
    queryset = ReportExecution.objects.filter(pk=pk, status=ReportExecution.Status.COMPLETED)
    if not request.user.is_superuser and request.user.role not in {"administrator", "manager", "auditor"}:
        queryset = queryset.filter(state__in=request.user.authorized_states.all()) | queryset.filter(state__isnull=True)
    report = get_object_or_404(queryset)
    if not report.file_path:
        raise Http404
    try:
        return FileResponse(open(report.file_path, "rb"), as_attachment=True)
    except OSError as exc:
        raise Http404 from exc
