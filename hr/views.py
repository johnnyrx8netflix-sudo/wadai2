from django.http import HttpResponse

def home(request):
    return HttpResponse("<h1>Wadai HR Portal</h1><p>稼働中です。</p><p><a href='/admin/'>管理画面へ</a></p>")
