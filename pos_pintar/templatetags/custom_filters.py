from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Ambil item dari dict dengan key"""
    return dictionary.get(key)

@register.filter
def concat(value, arg):
    """Gabungkan string value + arg"""
    return f"{value}{arg}"
