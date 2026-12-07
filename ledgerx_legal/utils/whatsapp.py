"""Pure WhatsApp helpers: phone normalization, click-to-chat link, Cloud API template payload."""
import re
from urllib.parse import quote


def normalize_phone(raw, default_country_code="20"):
	"""International digits without '+'. A leading 00 is dropped; a single leading 0 is a local number and gets the
	default country code; anything else is taken as already international. Raises ValueError when it cannot be a phone."""
	digits = re.sub(r"\D", "", str(raw or ""))
	if digits.startswith("00"):
		digits = digits[2:]
	elif digits.startswith("0"):
		digits = str(default_country_code) + digits[1:]
	if not 8 <= len(digits) <= 15:
		raise ValueError("The phone number is not valid")
	return digits


def build_link(raw_phone, text, default_country_code="20"):
	return f"https://wa.me/{normalize_phone(raw_phone, default_country_code)}?text={quote(text, safe='')}"


def build_template_payload(raw_phone, template, language, params, default_country_code="20"):
	return {
		"messaging_product": "whatsapp",
		"to": normalize_phone(raw_phone, default_country_code),
		"type": "template",
		"template": {
			"name": template,
			"language": {"code": language},
			"components": [{"type": "body", "parameters": [{"type": "text", "text": str(p)} for p in params]}],
		},
	}
