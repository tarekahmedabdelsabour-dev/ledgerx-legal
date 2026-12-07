function show_hijri(frm, field) {
	const d = frm.doc[field];
	if (!d) return frm.set_df_property(field, "description", "");
	frappe.call({
		method: "ledgerx_legal.api.get_hijri_label", args: { date: d },
		callback: (r) => frm.set_df_property(field, "description", r.message || ""),
	});
}

frappe.ui.form.on("Legal Deadline", {
	refresh(frm) {
		show_hijri(frm, "start_date");
		show_hijri(frm, "due_date");
		if (frm.is_new()) return;
		frappe.call({ method: "ledgerx_legal.api.log_access", type: "POST", args: { doctype: frm.doctype, name: frm.doc.name } });
		if (frm.doc.status === "Proposed") {
			frm.dashboard.set_headline(__("Proposed"), "orange");
			frm.add_custom_button(__("Confirm Deadline"), () => {
				frappe.call({
					method: "ledgerx_legal.api.confirm_deadline", type: "POST", args: { name: frm.doc.name }, freeze: true,
					callback: () => frm.reload_doc(),
				});
			});
		}
	},
	start_date: (frm) => show_hijri(frm, "start_date"),
});
