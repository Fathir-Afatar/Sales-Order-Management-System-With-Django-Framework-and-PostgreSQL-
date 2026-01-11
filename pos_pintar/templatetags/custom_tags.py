import datetime
from django import template

register = template.Library()

@register.simple_tag
def default_bulan():
    """Return bulan default dalam format YYYY-MM"""
    return datetime.date.today().strftime("%Y-%m")