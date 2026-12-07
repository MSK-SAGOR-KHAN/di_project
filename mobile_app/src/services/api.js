import AsyncStorage from "@react-native-async-storage/async-storage";
import axios from "axios";

// Change this IP to your FastAPI server LAN IP when testing on a physical Android device
export const API_BASE_URL = "http://192.168.0.100:8000/api/v1";

const TOKEN_KEY = "@halalverify_jwt";
const USER_KEY = "@halalverify_user";
const OFFLINE_CACHE_KEY = "@halalverify_offline_scans";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

apiClient.interceptors.request.use(async (config) => {
  const token = await AsyncStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function saveSession(token, user) {
  await AsyncStorage.setItem(TOKEN_KEY, token);
  await AsyncStorage.setItem(USER_KEY, JSON.stringify(user));
}

export async function loadSession() {
  const token = await AsyncStorage.getItem(TOKEN_KEY);
  const rawUser = await AsyncStorage.getItem(USER_KEY);
  return {
    token,
    user: rawUser ? JSON.parse(rawUser) : null,
  };
}

export async function clearSession() {
  await AsyncStorage.multiRemove([TOKEN_KEY, USER_KEY]);
}

export async function loginRequest(email, password) {
  const res = await apiClient.post("/auth/login", { email, password });
  await saveSession(res.data.access_token, res.data.user);
  return res.data;
}

export async function registerRequest(username, email, password) {
  const res = await apiClient.post("/auth/register", { username, email, password });
  await saveSession(res.data.access_token, res.data.user);
  return res.data;
}

export async function saveScanToOfflineCache(scanResult) {
  try {
    const raw = await AsyncStorage.getItem(OFFLINE_CACHE_KEY);
    const list = raw ? JSON.parse(raw) : [];
    const entry = {
      ...scanResult,
      cached_at: new Date().toISOString(),
    };
    const filtered = list.filter(
      (item) => !(item.barcode && entry.barcode && item.barcode === entry.barcode)
    );
    const updated = [entry, ...filtered].slice(0, 100);
    await AsyncStorage.setItem(OFFLINE_CACHE_KEY, JSON.stringify(updated));
  } catch (_) {}
}

export async function getOfflineCachedScans() {
  try {
    const raw = await AsyncStorage.getItem(OFFLINE_CACHE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch (_) {
    return [];
  }
}

export async function verifyImageUri(uri) {
  const filename = uri.split("/").pop() || "scan.jpg";
  const match = /\.(\w+)$/.exec(filename);
  const mimeType = match ? `image/${match[1]}` : "image/jpeg";

  const formData = new FormData();
  formData.append("file", {
    uri,
    name: filename,
    type: mimeType,
  });

  const res = await apiClient.post("/verify/image", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  await saveScanToOfflineCache(res.data);
  return res.data;
}

export async function verifyBarcodeValue(barcode) {
  try {
    const res = await apiClient.post("/verify/barcode", { barcode });
    await saveScanToOfflineCache(res.data);
    return { ...res.data, offline_fallback: false };
  } catch (err) {
    const cached = await getOfflineCachedScans();
    const hit = cached.find((item) => item.barcode === barcode);
    if (hit) {
      return { ...hit, offline_fallback: true };
    }
    throw err;
  }
}

export async function verifyIngredientsText(ingredientsText, productName = "Manual Check") {
  const res = await apiClient.post("/verify/ingredients", {
    ingredients_text: ingredientsText,
    product_name: productName,
  });
  await saveScanToOfflineCache(res.data);
  return res.data;
}

export async function fetchRemoteHistory() {
  const res = await apiClient.get("/history?limit=50");
  return res.data;
}

export async function fetchScanDetail(scanId) {
  const res = await apiClient.get(`/history/${scanId}`);
  return res.data;
}
