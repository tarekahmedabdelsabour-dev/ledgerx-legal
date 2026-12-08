frappe.ui.form.on("Court Case", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Case File"), () => {
			frappe.call({
				method: "ledgerx_legal.api.open_case_file",
				type: "POST",
				args: { court_case: frm.doc.name },
				callback: (r) => frappe.set_route("Form", "Legal Case File", r.message),
			});
		});
	},
});
