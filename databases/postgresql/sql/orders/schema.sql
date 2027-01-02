-- One item per order. Each run owns a fresh database.
CREATE SCHEMA capstone_pg;
SET search_path = capstone_pg, public;
CREATE TABLE stock (
    sku text PRIMARY KEY,
    available integer NOT NULL CHECK (available >= 0)
);
INSERT INTO stock VALUES ('BOOK', 0);

CREATE TABLE orders (
    order_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id int NOT NULL,
    request_id text NOT NULL,
    sku text NOT NULL CHECK (sku = 'BOOK'),
    qty int NOT NULL CHECK (qty > 0),
    amount int NOT NULL CHECK (amount = qty * 700),
    CONSTRAINT one_request UNIQUE (customer_id, request_id)
);
CREATE TABLE outbox (
    order_id bigint PRIMARY KEY REFERENCES orders,
    payment_key text NOT NULL UNIQUE,
    amount int NOT NULL,
    receipt bigint UNIQUE
);
CREATE TABLE responses (outcome text NOT NULL);
CREATE TABLE attempts (
    order_id bigint REFERENCES outbox,
    attempt int NOT NULL,
    receipt bigint,
    PRIMARY KEY (order_id, attempt)
);

-- A sequence is visible across transactions even when their snapshots differ.
-- The barrier is for the race demonstrations only. A failed worker must not hang the lab.
CREATE SEQUENCE arrivals;
CREATE FUNCTION meet(parties int) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    PERFORM nextval('arrivals');
    WHILE pg_sequence_last_value('arrivals') < parties LOOP
        PERFORM pg_sleep(0.002);
    END LOOP;
END $$;

CREATE FUNCTION place(buyer int, key_in text, units int, method text, seen int DEFAULT NULL)
RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    new_id bigint;
    remaining int;
    prior_qty int;
BEGIN
    INSERT INTO orders(customer_id, request_id, sku, qty, amount)
    VALUES (buyer, key_in, 'BOOK', units, units * 700)
    ON CONFLICT (customer_id, request_id) DO NOTHING
    RETURNING order_id INTO new_id;

    IF NOT FOUND THEN
        -- A separate statement gets a fresh snapshot under READ COMMITTED.
        SELECT qty INTO STRICT prior_qty FROM orders
         WHERE customer_id = buyer AND request_id = key_in;
        RETURN CASE WHEN prior_qty = units THEN 'replay' ELSE 'payload_mismatch' END;
    END IF;

    CASE method
        WHEN 'stale' THEN
            -- Deliberately broken: every buyer writes the same precomputed balance.
            UPDATE stock SET available = seen - units WHERE sku = 'BOOK' AND seen >= units;
        WHEN 'conditional' THEN
            UPDATE stock SET available = available - units
             WHERE sku = 'BOOK' AND available >= units;
        WHEN 'locked' THEN
            SELECT available INTO STRICT remaining FROM stock WHERE sku = 'BOOK' FOR UPDATE;
            UPDATE stock SET available = remaining - units
             WHERE sku = 'BOOK' AND remaining >= units;
        ELSE
            RAISE EXCEPTION 'Unsupported method %', method;
    END CASE;
    IF NOT FOUND THEN
        DELETE FROM orders WHERE order_id = new_id;
        RETURN 'sold_out';
    END IF;

    -- Claim, decrement and payment intent commit together. No provider call here.
    INSERT INTO outbox(order_id, payment_key, amount)
    VALUES (new_id, buyer::text || '/' || key_in, units * 700);
    RETURN 'created';
END $$;

CREATE VIEW totals AS
SELECT (SELECT count(*) FROM orders) AS orders,
       (SELECT coalesce(sum(qty), 0) FROM orders) AS units,
       (SELECT available FROM stock WHERE sku = 'BOOK') AS left_in_stock,
       (SELECT count(*) FROM outbox) AS intents,
       (SELECT count(*) FROM orders o JOIN outbox b USING (order_id)
         WHERE o.amount <> b.amount OR b.payment_key <> o.customer_id::text || '/' || o.request_id)
       AS mismatches;
