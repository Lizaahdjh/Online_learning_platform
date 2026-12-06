from rest_framework.response import Response


class ReadAfterWriteMixin:
    """
    Після створення/оновлення повертає об'єкт через read-серіалізатор,
    щоб у відповіді були всі обчислювані поля (lessons_count, lessons тощо).
    """

    read_serializer_class = None

    def get_read_serializer(self, instance):
        if self.read_serializer_class is None:
            raise NotImplementedError("Вкажіть read_serializer_class у ViewSet.")
        return self.read_serializer_class(
            instance, context=self.get_serializer_context()
        )

    def get_read_queryset(self):
        """За замовчуванням — той самий queryset, що й для читання."""
        return self.get_queryset()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        instance = self.get_read_queryset().get(pk=serializer.instance.pk)
        return Response(
            self.get_read_serializer(instance).data,
            status=201,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        fresh = self.get_read_queryset().get(pk=instance.pk)
        return Response(self.get_read_serializer(fresh).data)
