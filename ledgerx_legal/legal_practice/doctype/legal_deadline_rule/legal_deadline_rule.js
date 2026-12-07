frappe.ui.form.on("Legal Deadline Rule", {
	refresh(frm) {
		if (frm.is_new()) return;
		const reviewed = frm.doc.review_status === "Reviewed";
		frm.dashboard.set_headline(__(frm.doc.review_status), reviewed ? "green" : "orange");
		if (!reviewed && frappe.user.has_role("Legal Rules Reviewer")) {
			frm.add_custom_button(__("Mark as Reviewed"), () => {
				frappe.call({
					method: "ledgerx_legal.api.mark_rule_reviewed", type: "POST", args: { rule: frm.doc.name }, freeze: true,
					callback: () => frm.reload_doc(),
				});
			});
		}
	},
});
