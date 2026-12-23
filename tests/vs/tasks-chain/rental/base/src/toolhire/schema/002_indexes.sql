-- Lookups the counter does all day.
CREATE INDEX IF NOT EXISTS rentals_tool ON rentals (tool_id, return_date);
CREATE INDEX IF NOT EXISTS rentals_customer ON rentals (customer_id);
CREATE INDEX IF NOT EXISTS payments_rental ON payments (rental_id);
