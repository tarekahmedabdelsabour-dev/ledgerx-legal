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
		if (frm.doc.rule_review_status !== "Reviewed") {
			frm.dashboard.set_headline(__("RULE NOT REVIEWED - DRAFT DATE, DO NOT RELY ON IT"), "red");
		}
		if (frm.doc.status === "Confirmed") {
			const call = (method) => frappe.call({ method, type: "POST", args: { name: frm.doc.name }, freeze: true, callback: () => frm.reload_doc() });
			frm.add_custom_button(__("Complete Deadline"), () => call("ledgerx_legal.api.complete_deadline"));
			frm.add_custom_button(__("Mark as Missed"), () => call("ledgerx_legal.api.mark_deadline_missed"));
		}
		if (frm.doc.status === "Proposed") {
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
