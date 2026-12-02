
function normalizeStatus(status) {
  const normalizedStatus = String(status || "")
    .toUpperCase()
    .replaceAll("-", "_");

  const statusMap = {
    HALAL: "halal",
    HARAM: "non-halal",
    NON_HALAL: "non-halal",
    NEEDS_REVIEW: "syubhat",
    SYUBHAT: "syubhat",
  };

  return statusMap[normalizedStatus] || "syubhat";
}

function formatResult(result) {
  if (!result) {
    return null;
  }

  return {
    productName: result.productName || "Unknown Product",
    status: normalizeStatus(result.status),
    reason: result.reason || "No analysis explanation provided.",
    confidence:
      typeof result.confidence === "number"
        ? result.confidence
        : null,
    matchedTerms: Array.isArray(result.matchedTerms)
      ? result.matchedTerms
      : [],
    analyzedText: result.analyzedText || "",
    extractedText: result.extractedText || "",
    isDemo: Boolean(result.isDemo),
  };
}

export default formatResult;
