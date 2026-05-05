

   DROP TABLE IF EXISTS t1;

   CREATE TABLE t1
      (
      col1     TEXT NOT NULL PRIMARY KEY,
      col2     TEXT,
      col3     TEXT,
      col4     TEXT
      );


   DROP TABLE IF EXISTS my_outbox;

   CREATE TABLE my_outbox
      (
      id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      aggregate_type  VARCHAR(255) NOT NULL,  -- e.g., 'Order', 'Transaction'
      aggregate_id    VARCHAR(255) NOT NULL,  -- e.g., order ID
      event_type      VARCHAR(255) NOT NULL,  -- e.g., 'OrderCreated'
      payload         JSONB NOT NULL,         -- The actual event data
      created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      processed       BOOLEAN DEFAULT FALSE
      );

   CREATE INDEX idx_outbox_unprocessed 
      ON my_outbox(processed, created_at) 
      WHERE processed = FALSE;




