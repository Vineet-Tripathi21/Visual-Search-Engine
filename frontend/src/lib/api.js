import { searchByImage, searchMultimodal, searchByText } from "../api/client";

/**
 * searchProducts — bridges the FloatingSearchBar's generic FormData
 * (query_text, image, image_weight, top_k) to the real backend, which
 * has three distinct endpoints with different field names:
 *   - POST /api/search/image        (file)
 *   - POST /api/search/text         (text)
 *   - POST /api/search/multimodal   (file, text, image_weight)
 *
 * It also flattens the response so ProductCard's flat `product.match_score`
 * works, since the backend actually returns:
 *   { results: [{ product: {...}, similarity_score: 0-100 }], search_id }
 */
export async function searchProducts(formData) {
  const file = formData.get("image");
  const text = (formData.get("query_text") || "").toString().trim();
  const topK = Number(formData.get("top_k")) || 10;
  const imageWeight = Number(formData.get("image_weight"));

  let raw;
  if (file && text) {
    raw = await searchMultimodal(file, text, { imageWeight: isNaN(imageWeight) ? 0.7 : imageWeight, topK });
  } else if (file) {
    raw = await searchByImage(file, { topK });
  } else if (text) {
    raw = await searchByText(text, { topK });
  } else {
    throw new Error("Provide an image, text, or both to search.");
  }

  const results = (raw.results || []).map((r) => ({
    ...r.product,
    match_score: Math.round(r.similarity_score),
  }));

  return { results, search_id: raw.search_id };
}
