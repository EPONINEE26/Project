from django import forms
from django.utils import timezone
from .models import Baby, CareRecord, CommunityPost


class BabyForm(forms.ModelForm):
    class Meta:
        model = Baby
        fields = ['display_name', 'birth_date']
        widgets = {'birth_date': forms.DateInput(attrs={'type': 'date'})}

    def clean_birth_date(self):
        day = self.cleaned_data['birth_date']
        if day > timezone.localdate():
            raise forms.ValidationError('오늘 또는 이전 날짜를 선택하세요.')
        return day


class RecordForm(forms.ModelForm):
    class Meta:
        model = CareRecord
        fields = ['record_date', 'record_time', 'kind', 'feed_ml', 'sleep_min',
                  'diaper_note', 'temperature', 'condition_note']
        widgets = {'record_date': forms.DateInput(attrs={'type': 'date'}),
                   'record_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time'}),
                   'condition_note': forms.Textarea(attrs={'rows': 2})}

    def clean(self):
        data = super().clean()
        kind = data.get('kind')
        if kind == 'FEED' and not data.get('feed_ml'):
            self.add_error('feed_ml', '수유량을 1mL 이상 입력하세요.')
        if kind == 'SLEEP' and not 1 <= (data.get('sleep_min') or 0) <= 1440:
            self.add_error('sleep_min', '수면 시간을 1~1440분으로 입력하세요.')
        if kind != 'FEED':
            data['feed_ml'] = None
        if kind != 'SLEEP':
            data['sleep_min'] = None
        if kind != 'DIAPER':
            data['diaper_note'] = ''
        return data


class PostForm(forms.ModelForm):
    class Meta:
        model = CommunityPost
        fields = ['title', 'body']
        widgets = {'body': forms.Textarea(attrs={'rows': 7})}
