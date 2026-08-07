# Local application
from pos_pintar.models.pengaturan import PengaturanUmum

def pengaturan_umum(request):
    """
    [Context Processor] Provide global site settings to all templates.
    
    NOTE: 'pengaturan_umum' translates to 'general_settings' in Indonesian.
    This function acts as a Django context processor, fetching the global 
    configuration so it can be accessed in any HTML template.

    Args:
        request (HttpRequest): The Django request object.

    Returns:
        dict: A dictionary with the key 'pengaturan' containing the 
              PengaturanUmum (GeneralSettings) model instance.
    """
    pengaturan = PengaturanUmum.objects.first()
    return {'pengaturan': pengaturan}