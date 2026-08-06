"""
GEO Insight backend application package.

This package contains the FastAPI application, organized using a
clean-architecture-inspired layout:

    app/
        main.py       -> application entrypoint / FastAPI app factory
        config.py     -> environment-driven settings
        routes/       -> HTTP layer (FastAPI routers, request/response wiring)
        services/     -> business logic layer (currently placeholders)
        models/       -> Pydantic schemas (request/response contracts)
        utils/        -> cross-cutting concerns (logging, helpers)
        prompts/      -> future home for LLM prompt templates (not used yet)
"""
