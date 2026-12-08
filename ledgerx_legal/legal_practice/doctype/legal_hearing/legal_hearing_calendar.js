frappe.views.calendar["Legal Hearing"] = {
	field_map: { start: "hearing_date", end: "hearing_date", id: "name", title: "court_case" },
	get_events_method: "frappe.desk.calendar.get_events",
};
