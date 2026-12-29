from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("demo/sync/", views.sync_demo, name="sync-demo"),
    path("demo/thread/", views.thread_demo, name="thread-demo"),
    path("demo/transaction/", views.transaction_demo, name="transaction-demo"),
]
