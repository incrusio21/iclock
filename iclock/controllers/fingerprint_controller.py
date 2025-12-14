# Copyright (c) 2025, DAS and contributors
# For license information, please see license.txt

import json

from frappe.model.document import Document

class FingerprintController(Document):
    
	def set_details(self, body):
		result = [row.split('\t') for row in body if row.strip()]
		self.data = json.dumps(result)