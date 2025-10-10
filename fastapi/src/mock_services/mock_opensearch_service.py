import logging
from typing import Any, Dict, List

from src.mock_services.mock_oss_return import return_1, return_2

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger()
logger.setLevel(logging.INFO)


class MockOpenSearchService:
    def __init__(self):
        logger.info("**MOCK** OpenSearchService initialized with host")

    async def hybrid_search(
        self, query_text: str, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search (text + vector)
        """

        ret_val = []
        if "return_1" in query_text:
            for i in return_1:
                ret_val.append(i)
        elif "return_2" in query_text:
            for i in return_2:
                ret_val.append(i)
        else:
            pass
        return ret_val
