# System design

The web app calls the FastAPI service over versioned REST. The API resolves learner identity, then calls the application service and repository. Skill engines accept validated content and depend on a narrow text-provider interface. PostgreSQL is the production persistence target. A local SQLite database supports the same user journey in development.
