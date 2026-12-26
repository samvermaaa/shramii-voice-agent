-- Tomorrow's schedule by technician.
SELECT t.name AS technician, s.slot, c.name AS customer, v.appliance, v.status, s.reason
FROM final_schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN visits v      ON v.id = s.visit_id
JOIN customers c   ON c.id = v.customer_id
WHERE s.visit_date = CURRENT_DATE + 1
ORDER BY t.id, s.slot;
