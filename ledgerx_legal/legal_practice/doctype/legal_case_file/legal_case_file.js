frappe.ui.form.on("Legal Case File", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Upload documents"), () => {
			new frappe.ui.FileUploader({
				allow_multiple: true,
				make_attachments_public: false,
				restrictions: { allowed_file_types: ["image/*", ".pdf", ".doc", ".docx"] },
				on_success: (file) => {
					frm._pending_files = frm._pending_files || [];
					frm._pending_files.push(file.file_url);
					clearTimeout(frm._pending_timer);
					// files arrive one by one: wait until the batch stops growing, then file them all together
					frm._pending_timer = setTimeout(() => {
						const urls = frm._pending_files;
						frm._pending_files = [];
						frappe.call({
							method: "ledgerx_legal.api.add_case_documents",
							type: "POST",
							args: { case_file: frm.doc.name, file_urls: urls },
							freeze: true,
							callback: (r) => {
								frappe.show_alert({ message: __("{0} documents added", [r.message.added]), indicator: "green" });
								frm.reload_doc();
							},
						});
					}, 1500);
				},
			});
		}).addClass("btn-primary");
		frm.add_custom_button(__("View documents"), () => {
			frappe.route_options = { case_file: frm.doc.name };
			frappe.set_route("List", "Legal Case Document", "Image");
		});
	},
});
