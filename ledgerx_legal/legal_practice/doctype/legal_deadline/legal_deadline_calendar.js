frappe.views.calendar["Legal Deadline"] = {
	field_map: { start: "due_date", end: "due_date", id: "name", title: "court_case" },
	get_events_method: "frappe.desk.calendar.get_events",
};
