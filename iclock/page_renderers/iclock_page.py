# Copyright (c) 2025, DAS and contributors
# For license information, please see license.txt
import re

import frappe
from frappe.utils import now
from frappe.website.page_renderers.base_template_page import BaseTemplatePage

from iclock.iclock.adms import ADMS, ICLOCK_MAP, DEVICE_DOC

class IclockPage(BaseTemplatePage):
    def __init__(self, path, http_status_code=None):
        super().__init__(path=path, http_status_code=http_status_code)
        self.set_iclock_path()

    def get(self, key, default=None):
        return getattr(self, key, default)
    
    def set_iclock_path(self):
        """
        set path for iclock
        """

        self.iclock = self.name = ""
        self.method = frappe.request.method
        path = self.path.split("/")

        if len(path) > 1:
            self.iclock = path[0]
            self.uri_name = path[1]
        
    def can_render(self):

        # uri pasti iclock
        return (
			self.iclock == "iclock" and 
            self.uri_name in ICLOCK_MAP
		)
           
    def run_pymodule_method(self, method_name):
        if hasattr(self.pymodule, method_name):
            import inspect

            method = getattr(self.pymodule, method_name)
            if inspect.getfullargspec(method).args:
                return method(self.context)
            else:
                return method()
    
    @staticmethod
    def hook(f):
        """Decorator: Make method `hookable` (i.e. extensible by another app).

        Note: If each hooked method returns a value (dict), then all returns are
        collated in one dict and returned. Ideally, don't return values in hookable
        methods, set properties in the document."""

        def compose(fn, *hooks):
            def runner(self):
                data = fn(self)
                for f in hooks:
                    data = f(self, data)

                frappe.db.set_value(DEVICE_DOC, self.fingerprint, {
                    "status": "Online",
                    "last_activity": now(),
                })

                return data

            return runner

        def composer(self, method):
            hooks = []
            doc_events = frappe.get_hooks("iclock_renderer", {})
            for handler in doc_events.get(method, []):
                hooks.append(frappe.get_attr(handler))

            composed = compose(f, *hooks)
            return composed(self)

        return composer
	
    def render(self):
        # file descriptor to be left open, closed by middleware
        self.init_context()
        method = f"{self.uri_name}_{self.method.lower()}"

        args = frappe._dict(params=frappe.form_dict)
        if self.method == "POST":
            raw_content = frappe.request.get_data(as_text=True)
            args.body = re.split(r'\r\n|\r|,|\n', raw_content)
        
        adms = ADMS(args)        
        def fn(self):
            method_object = getattr(self, method, None) 
            # Cannot have a field with same name as method
            # If method found in __dict__, expect it to be callable
            if method in adms.__dict__ or callable(method_object):
                return method_object()
            
        context = IclockPage.hook(fn)(adms, method)
        
        # commit semua perubahan db
        frappe.db.commit()

        return self.build_response(context)