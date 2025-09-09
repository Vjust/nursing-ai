import logging
import os

import weaviate
import weaviate.classes.config as wc


class ClientConnection:
    def __init__(self):
        self.client = weaviate.connect_to_local(
            headers={
                "X-AWS-Access-Key": os.getenv("AWS_ACCESS_KEY_ID"),
                "X-AWS-Secret-Key": os.getenv("AWS_SECRET_ACCESS_KEY"),
            }
        )
        self.client.connect()
        logging.info("Connected to Weaviate")
        self.class_name = "rag_docs"

    def get_client(self):
        return self.client

    def delete_collection(self):
        if self.client.collections.exists(self.class_name):
            self.client.collections.delete(self.class_name)
            logging.info(f"Deleted existing collection: {self.class_name}")

    def create_collection(self):
        self.delete_collection()
        if not self.client.collections.exists(self.class_name):
            self.client.collections.create(
                name=self.class_name,
                vector_config=wc.Configure.Vectors.text2vec_aws(
                    service="bedrock",
                    model="cohere.embed-english-v3",
                    region="us-east-1",
                ),
                generative_config=wc.Configure.Generative.aws(
                    service="bedrock",
                    model="amazon.titan-text-express-v1",
                    region="us-east-1",
                ),
                properties=[
                    wc.Property(
                        name="DocText",
                        data_type=wc.DataType.TEXT,
                        index_filter=True,
                        index_search=True,
                    ),
                    wc.Property(
                        name="Source",
                        data_type=wc.DataType.TEXT,
                        skip_vectorization=True,
                        index_filter=True,
                        index_search=True,
                    ),
                    wc.Property(
                        name="IngestionDate",
                        data_type=wc.DataType.DATE,
                        index_filter=True,
                        index_search=True,
                    ),
                    wc.Property(
                        name="IngestedBy",
                        data_type=wc.DataType.TEXT,
                        index_filter=True,
                        index_search=True,
                    ),
                ],
            )
            logging.info(f"Created collection: {self.class_name}")

    def get_collection(self):
        if self.client.collections.exists(self.class_name):
            return self.client.collections.get(self.class_name)
        else:
            logging.error(f"Collection {self.class_name} does not exist.")
            return None


if __name__ == "__main__":
    connection = ClientConnection()
    client = connection.get_client()
    connection.delete_collection()
    connection.create_collection()
    connection.get_collection()
