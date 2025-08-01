import json
import logging
from src.config import DEFAULT_COUNTRY, SAVE_TO_MEILISEARCH
from src.scrapers.nineteen_hz import get_19hz_events
from src.normalizer import normalize_ra_event
from src.deduplicator import deduplicate_events
from src.savers import save_to_file, save_to_meilisearch

# --- Logging Setup ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def lambda_handler(event, context):
    """
    Main AWS Lambda handler function.
    """
    logging.info("Starting event scraping process.")
    
    # The `event` payload can be used to specify parameters like country and max_events
    country_to_scrape = event.get("country", DEFAULT_COUNTRY)
    max_events = event.get("max_events", 50)

    # --- Scrape ---
    # For now, we only support US which defaults to SF region for 19hz
    if country_to_scrape == "us":
        raw_events = get_19hz_events("sf")
    else:
        raw_events = []
    
    logging.info(f"Found {len(raw_events)} raw events.")

    # --- Normalize ---
    normalized_events = [
        norm_event for event in raw_events
        if (norm_event := normalize_ra_event(event)) is not None
    ]
    logging.info(f"{len(normalized_events)} events successfully normalized.")
    
    # --- Limit Events ---
    if max_events > 0:
        normalized_events = normalized_events[:max_events]
        logging.info(f"Limiting to a maximum of {len(normalized_events)} events.")

    # --- Deduplicate ---
    final_events = deduplicate_events(normalized_events)
    logging.info(f"{len(final_events)} events remaining after deduplication.")

    # --- Save ---
    if SAVE_TO_MEILISEARCH:
        save_to_meilisearch(final_events)
    else:
        save_to_file(final_events)

    logging.info("Scraping process finished.")
    return {
        'statusCode': 200,
        'body': json.dumps(f'Successfully scraped and saved {len(final_events)} events.')
    }

if __name__ == "__main__":
    """
    Allows the script to be run locally for testing.
    """
    test_event = {"country": "us", "max_events": 1000000} 
    lambda_handler(test_event, None)
