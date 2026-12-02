
import api from "../lib/axios";

async function analyzeImage(file) {
  if (!file) {
    throw new Error("Please select an image first.");
  }

  const formData = new FormData();
  formData.append("file", file);

  try {
    const response = await api.post("/api/analyze", formData);

    return {
      ...response.data,
      isDemo: false,
    };
  } catch (error) {
    if (error.response) {
      throw new Error(
        error.response.data?.detail ||
          `Analysis failed with status ${error.response.status}.`
      );
    }

    if (error.code === "ECONNABORTED") {
      throw new Error("Analysis timed out. Please try again.");
    }

    throw new Error(
      error.message || "Unable to connect to the analysis server."
    );
  }
}

export default analyzeImage;
