# Production data handling

The backend transmits consented audio only to the configured speech provider. It stores text transcripts and associated assessment records. Session deletion removes the corresponding aggregate. Production configuration requires a real Sarvam key, PostgreSQL and Supabase token verification settings. The API logs request identifiers, route templates, timing and status without logging transcripts.
