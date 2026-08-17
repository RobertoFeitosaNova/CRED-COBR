from rest_framework import serializers

from .models import AgreementInstallment, CollectionInteraction, CollectionStatus, PaymentAgreement, PaymentPromise


class CollectionStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = CollectionStatus
        fields = ["id", "receivable", "status", "notes", "expected_payment_date", "expected_amount", "next_action", "updated_by", "updated_at"]
        read_only_fields = ["id", "updated_by", "updated_at"]


class CollectionInteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CollectionInteraction
        fields = ["id", "channel", "notes", "next_action", "created_at"]
        read_only_fields = ["id", "created_at"]


class PaymentPromiseSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentPromise
        fields = ["id", "promised_date", "promised_amount", "status", "created_at"]
        read_only_fields = ["id", "status", "created_at"]


class AgreementInstallmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgreementInstallment
        fields = ["number", "due_date", "amount", "paid_at"]


class PaymentAgreementSerializer(serializers.ModelSerializer):
    installments = AgreementInstallmentSerializer(many=True, read_only=True)
    first_due_date = serializers.DateField(write_only=True, required=False)

    class Meta:
        model = PaymentAgreement
        fields = ["id", "negotiated_amount", "installment_count", "periodicity_days", "status", "first_due_date", "installments", "created_at"]
        read_only_fields = ["id", "status", "installments", "created_at"]
