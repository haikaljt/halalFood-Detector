
import { useState } from "react";
import { predictIngredients } from "../../../services/halalApi";

export function useIngredientAnalysis() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const analyzeIngredients = async (ingredients) => {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await predictIngredients(ingredients);
      setResult(data);
      return data;
    } catch (err) {
      setError(err.message || "Analysis failed.");
      return null;
    } finally {
      setLoading(false);
    }
  };

  return {
    result,
    loading,
    error,
    analyzeIngredients,
  };
}
