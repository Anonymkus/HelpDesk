from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Category, Comment, Ticket


class LoginForm(AuthenticationForm):
    role = forms.ChoiceField(
        label="Роль", choices=(("user", "Пользователь"), ("staff", "Администратор")), required=False,
    )
    username = forms.CharField(
        label="Логин",
        widget=forms.TextInput(attrs={"autocomplete": "username", "placeholder": "Введите логин"}),
    )
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"autocomplete": "current-password", "placeholder": "Введите пароль"}
        ),
    )


    def clean(self):
        data = super().clean()
        role = data.get("role")
        user = self.get_user()
        if user is not None and role and user.is_staff != (role == "staff"):
            actual_role = "Администратор" if user.is_staff else "Пользователь"
            raise forms.ValidationError(
                f"Для этой учётной записи выберите роль «{actual_role}».", code="role_mismatch",
            )
        return data


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(label="Имя", max_length=150, required=False)
    last_name = forms.CharField(label="Фамилия", max_length=150, required=False)
    email = forms.EmailField(label="Электронная почта", max_length=254)
    password1 = forms.CharField(
        label="Пароль",
        strip=False,
        help_text="От 8 символов. Избегайте простых паролей, последовательностей и личных данных.",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password2 = forms.CharField(
        label="Подтвердите пароль",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email", "first_name", "last_name")
        labels = {"username": "Логин"}
        help_texts = {"username": "Буквы, цифры и символы @ . + - _"}


class ProfileForm(forms.ModelForm):
    email = forms.EmailField(label="Электронная почта", max_length=254)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")
        labels = {"first_name": "Имя", "last_name": "Фамилия"}


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ("title", "description", "category", "priority", "reported_on")
        labels = {"category": "Категория"}
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Например, не удаётся войти в аккаунт"}),
            "description": forms.Textarea(
                attrs={"rows": 6, "placeholder": "Что произошло? Какие действия привели к проблеме?"}
            ),
            "reported_on": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "Выберите категорию"
        self.fields["reported_on"].input_formats = ["%Y-%m-%d"]
        self.fields["reported_on"].widget.attrs["max"] = timezone.localdate().isoformat()

    def clean_reported_on(self):
        day = self.cleaned_data["reported_on"]
        if day > timezone.localdate():
            raise forms.ValidationError("Дата создания не может быть в будущем.")
        return day


class TicketUpdateForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ("status", "priority")


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("body",)
        widgets = {"body": forms.Textarea(attrs={"rows": 3, "placeholder": "Напишите сообщение…"})}


class TicketFilter(forms.Form):
    q = forms.CharField(label="Поиск", required=False, max_length=140,
        widget=forms.TextInput(attrs={"type": "search", "placeholder": "Название или HD-0001"}))
    status = forms.ChoiceField(label="Статус", choices=[("", "Все статусы"), *Ticket.Status.choices], required=False)
    category = forms.ModelChoiceField(label="Категория", queryset=Category.objects.all(), empty_label="Все категории", required=False)
    priority = forms.ChoiceField(label="Приоритет", choices=[("", "Все приоритеты"), *Ticket.Priority.choices], required=False)
    sort = forms.ChoiceField(label="По дате", choices=[("", "Сначала новые"), ("oldest", "Сначала старые")], required=False)
