from google.cloud import translate as google_translate
 
PROJECT_ID = "project-25a7f06d-264e-4bcb-9de"
 
 
def translate(text: str, source_lang: str = "en", target_lang: str = "vi") -> str:
    client = google_translate.TranslationServiceClient()
    parent = f"projects/{PROJECT_ID}/locations/global"
 
    response = client.translate_text(
        request={
            "parent": parent,
            "contents": [text],
            "mime_type": "text/plain",
            "source_language_code": source_lang,
            "target_language_code": target_lang,
        }
    )
 
    return response.translations[0].translated_text