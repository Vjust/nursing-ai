import React, { useState } from "react";

const S3ToWeaviateUI: React.FC = () => {
  const [bucketName, setBucketName] = useState("");
  const [downloadPath, setDownloadPath] = useState("");
  const [status, setStatus] = useState("");

  const handleStart = async () => {
    setStatus("Starting process...");
    try {
      //call POST endpoint in ./api.py to trigger the S3 to Weaviate process
      const response = await fetch("http://localhost:8000/ingestion", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ bucketName, downloadPath }),
      });

      if (!response.ok) {
        throw new Error("Network response was not ok");
      }

      setStatus("Process completed successfully.");
    } catch (error) {
      if (error instanceof Error) {
        setStatus("An error occurred: " + error.message);
      } else {
        setStatus("An unknown error occurred.");
      }
    }
  };

  return (
    <div>
      <h1>S3 to Weaviate</h1>
      <div>
        <label>
          S3 Bucket Name:
          <input
            type="text"
            value={bucketName}
            onChange={(e) => setBucketName(e.target.value)}
          />
        </label>
      </div>
      <div>
        <label>
          Local Download Path:
          <input
            type="text"
            value={downloadPath}
            onChange={(e) => setDownloadPath(e.target.value)}
          />
        </label>
      </div>
      <button onClick={handleStart}>Start Process</button>
      <div>
        <p>Status: {status}</p>
      </div>
    </div>
  );
};

export default S3ToWeaviateUI;
