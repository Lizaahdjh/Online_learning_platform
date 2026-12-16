from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter

from config.validators import no_control_characters


class SafeSearchFilter(SearchFilter):
    """Обмежує довжину пошукового запиту (захист від DoS)."""

    max_length = 200

    def get_search_terms(self, request):
        # 1. Перевіряємо СИРИЙ параметр ДО split()
        raw = request.query_params.get(self.search_param, "")
        if raw:
            try:
                no_control_characters(raw)
            except DjangoValidationError as exc:
                raise ValidationError({"search": [str(exc.messages[0])]}) from exc

        # 2. Стандартна обробка (split, довжина)
        terms = super().get_search_terms(request)
        total_length = sum(len(term) for term in terms)
        if total_length > self.max_length:
            raise ValidationError(
                {
                    "search": [
                        f"Максимальна довжина пошуку — {self.max_length} символів."
                    ]
                }
            )
        return terms


class DeterministicOrderingFilter(OrderingFilter):
    """
    Гарантує детермінований порядок: до будь-якого сортування
    додається 'id' як останній критерій (аналог ThenBy(x => x.Id)).
    """

    def filter_queryset(self, request, queryset, view):
        ordering = self.get_ordering(request, queryset, view)
        if ordering:
            if "id" not in ordering and "-id" not in ordering:
                ordering = list(ordering) + ["id"]
            return queryset.order_by(*ordering)
        return queryset
