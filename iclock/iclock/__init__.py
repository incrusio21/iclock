# Copyright (c) 2025, DAS and contributors
# For license information, please see license.txt

import frappe
from frappe import clear_last_message

def get_iclock_settings(key: str):
	"""Return the value associated with the given `key` from Iclock Settings DocType."""
	if not (iclock_settings := getattr(frappe.local, "iclock_settings", None)):
		try:
			frappe.local.iclock_settings = iclock_settings = frappe.get_cached_doc("Iclock Settings")
		except frappe.DoesNotExistError:  # possible during new install
			clear_last_message()
			return

	return iclock_settings.get(key)
