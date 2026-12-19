-- Esquema mínimo del esqueleto andante. El hito 7 lo sustituye por migraciones.
CREATE TABLE fact_check (
    id uuid PRIMARY KEY,
    reports jsonb NOT NULL
);
