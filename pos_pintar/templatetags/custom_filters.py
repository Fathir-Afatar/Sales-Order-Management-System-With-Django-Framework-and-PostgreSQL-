from django import template
from django.contrib.humanize.templatetags.humanize import intcomma

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Ambil item dari dict dengan key"""
    return dictionary.get(key)

@register.filter
def concat(value, arg):
    """Gabungkan string value + arg"""
    return f"{value}{arg}"

@register.filter
def format_value(val):
    try:
        # kalau angka
        return intcomma(int(val))
    except (ValueError, TypeError):
        # kalau string
        return val or "-"