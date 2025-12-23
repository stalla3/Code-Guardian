"""Main application entry point."""

from api.routes import create_app
from ai.llm_provider import LLMProvider, MockLLMProvider, OpenAIProvider
from graph.neo4j_client import Neo4jClient
from config.settings import get_settings
from utils.logger import setup_logger

if __name__ == "__main__":
    # Load settings
    settings = get_settings()

    # Setup logging
    logger = setup_logger(level=settings.log_level, log_file=settings.log_file)
    logger.info("Starting CodeGuardian application")

    # Initialize LLM provider
    llm_provider: LLMProvider
    if settings.llm_provider == "openai":
        if not settings.openai_api_key:
            logger.warning(
                "OpenAI API key not found, falling back to MockLLMProvider"
            )
            llm_provider = MockLLMProvider()
        else:
            llm_provider = OpenAIProvider(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                base_url=settings.openai_base_url,
            )
            logger.info(f"Using OpenAI provider with model {settings.openai_model}")
    else:
        llm_provider = MockLLMProvider()
        logger.info("Using MockLLMProvider (for testing/development)")

    # Initialize Neo4j client
    neo4j_client = Neo4jClient(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password,
    )

    # Create Flask app
    app = create_app(llm_provider=llm_provider, neo4j_client=neo4j_client)

    # Run application
    logger.info(f"Starting Flask server on {settings.flask_host}:{settings.flask_port}")
    app.run(
        host=settings.flask_host,
        port=settings.flask_port,
        debug=settings.flask_debug,
    )

