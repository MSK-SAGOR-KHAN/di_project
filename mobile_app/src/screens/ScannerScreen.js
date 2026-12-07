import React, { useRef, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Image,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { CameraView, useCameraPermissions } from "expo-camera";
import * as ImagePicker from "expo-image-picker";
import { Ionicons } from "@expo/vector-icons";
import {
  verifyBarcodeValue,
  verifyImageUri,
  verifyIngredientsText,
} from "../services/api";
import { useTheme } from "../theme/ThemeContext";

export default function ScannerScreen() {
  const { colors } = useTheme();
  const cameraRef = useRef(null);
  const [permission, requestPermission] = useCameraPermissions();

  const [cameraActive, setCameraActive] = useState(false);
  const [barcodeInput, setBarcodeInput] = useState("");
  const [ingredientsInput, setIngredientsInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [scannedBarcodeLock, setScannedBarcodeLock] = useState(false);

  const openCamera = async () => {
    if (!permission?.granted) {
      const res = await requestPermission();
      if (!res.granted) {
        Alert.alert("Permission Required", "Camera permission is required to scan products.");
        return;
      }
    }
    setScannedBarcodeLock(false);
    setCameraActive(true);
  };

  const capturePhoto = async () => {
    if (!cameraRef.current) return;
    setLoading(true);
    try {
      const photo = await cameraRef.current.takePictureAsync({ quality: 0.85 });
      setCameraActive(false);
      const data = await verifyImageUri(photo.uri);
      setResult(data);
    } catch (err) {
      Alert.alert("Scan Error", err?.response?.data?.detail || "Failed to analyze captured photo.");
    } finally {
      setLoading(false);
    }
  };

  const pickFromGallery = async () => {
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) {
      Alert.alert("Permission Required", "Gallery permission is needed to select product images.");
      return;
    }
    const picked = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.85,
    });
    if (picked.canceled || !picked.assets?.length) return;

    setLoading(true);
    try {
      const data = await verifyImageUri(picked.assets[0].uri);
      setResult(data);
    } catch (err) {
      Alert.alert("Analysis Error", err?.response?.data?.detail || "Could not process selected image.");
    } finally {
      setLoading(false);
    }
  };

  const handleBarcodeLookup = async (codeOverride) => {
    const code = (codeOverride || barcodeInput).trim();
    if (!code) {
      Alert.alert("Missing Barcode", "Enter or scan a valid product barcode.");
      return;
    }
    setLoading(true);
    try {
      const data = await verifyBarcodeValue(code);
      setResult(data);
    } catch (err) {
      Alert.alert("Lookup Error", "Barcode lookup failed and no offline cache match was found.");
    } finally {
      setLoading(false);
    }
  };

  const handleManualIngredients = async () => {
    if (!ingredientsInput.trim()) {
      Alert.alert("Empty Input", "Paste or type an ingredient list to verify.");
      return;
    }
    setLoading(true);
    try {
      const data = await verifyIngredientsText(ingredientsInput.trim());
      setResult(data);
    } catch (err) {
      Alert.alert("Verification Error", err?.response?.data?.detail || "Failed to verify ingredients.");
    } finally {
      setLoading(false);
    }
  };

  const getVerdictBadgeStyle = (verdict) => {
    if (verdict === "Halal") return { bg: colors.halalBg, fg: colors.halalText, icon: "checkmark-circle" };
    if (verdict === "Haram") return { bg: colors.haramBg, fg: colors.haramText, icon: "close-circle" };
    return { bg: colors.mushboohBg, fg: colors.mushboohText, icon: "alert-circle" };
  };

  if (cameraActive) {
    return (
      <View style={styles.cameraContainer}>
        <CameraView
          ref={cameraRef}
          style={styles.camera}
          facing="back"
          barcodeScannerSettings={{
            barcodeTypes: ["ean13", "ean8", "upc_a", "upc_e", "code128"],
          }}
          onBarcodeScanned={({ data }) => {
            if (!scannedBarcodeLock && data) {
              setScannedBarcodeLock(true);
              setCameraActive(false);
              setBarcodeInput(data);
              handleBarcodeLookup(data);
            }
          }}
        >
          <View style={styles.cameraOverlay}>
            <Text style={styles.cameraHint}>
              Align product front, ingredient label, or barcode inside frame
            </Text>
            <View style={styles.cameraActions}>
              <TouchableOpacity
                style={[styles.camBtn, { backgroundColor: "#334155" }]}
                onPress={() => setCameraActive(false)}
              >
                <Ionicons name="close" size={24} color="#FFF" />
                <Text style={styles.camBtnText}>Cancel</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.camBtn, { backgroundColor: colors.primary }]}
                onPress={capturePhoto}
              >
                <Ionicons name="camera" size={24} color="#FFF" />
                <Text style={styles.camBtnText}>Capture Label</Text>
              </TouchableOpacity>
            </View>
          </View>
        </CameraView>
      </View>
    );
  }

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.content}
    >
      <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
        <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
          Scan Packaged Food Product
        </Text>
        <Text style={[styles.sectionSub, { color: colors.textSecondary }]}>
          Capture packaging via camera, pick from gallery, or scan barcode
        </Text>

        <View style={styles.rowButtons}>
          <TouchableOpacity
            style={[styles.actionTile, { backgroundColor: colors.primary }]}
            onPress={openCamera}
          >
            <Ionicons name="camera" size={28} color={colors.primaryText} />
            <Text style={[styles.actionTileText, { color: colors.primaryText }]}>Live Camera</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[
              styles.actionTile,
              {
                backgroundColor: colors.surfaceElevated,
                borderColor: colors.border,
                borderWidth: 1,
              },
            ]}
            onPress={pickFromGallery}
          >
            <Ionicons name="images" size={28} color={colors.primary} />
            <Text style={[styles.actionTileText, { color: colors.textPrimary }]}>Gallery</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.inlineInputRow}>
          <TextInput
            style={[
              styles.inlineInput,
              {
                backgroundColor: colors.surfaceElevated,
                color: colors.textPrimary,
                borderColor: colors.border,
              },
            ]}
            placeholder="Enter Barcode (e.g., 8901058851234)"
            placeholderTextColor={colors.textSecondary}
            value={barcodeInput}
            onChangeText={setBarcodeInput}
            keyboardType="numeric"
          />
          <TouchableOpacity
            style={[styles.inlineBtn, { backgroundColor: colors.primary }]}
            onPress={() => handleBarcodeLookup()}
          >
            <Ionicons name="barcode-outline" size={22} color={colors.primaryText} />
          </TouchableOpacity>
        </View>

        <TextInput
          style={[
            styles.textArea,
            {
              backgroundColor: colors.surfaceElevated,
              color: colors.textPrimary,
              borderColor: colors.border,
            },
          ]}
          placeholder="Or paste ingredients list (e.g., Wheat flour, Sugar, Palm oil, E471, Gelatin)..."
          placeholderTextColor={colors.textSecondary}
          value={ingredientsInput}
          onChangeText={setIngredientsInput}
          multiline
          numberOfLines={3}
        />
        <TouchableOpacity
          style={[styles.secondaryBtn, { borderColor: colors.primary }]}
          onPress={handleManualIngredients}
        >
          <Text style={[styles.secondaryBtnText, { color: colors.primary }]}>
            Verify Ingredient Text
          </Text>
        </TouchableOpacity>
      </View>

      {loading && (
        <View style={styles.loadingBox}>
          <ActivityIndicator size="large" color={colors.primary} />
          <Text style={[styles.loadingText, { color: colors.textSecondary }]}>
            Running YOLO11 Detection, EasyOCR & SHAP Explainability...
          </Text>
        </View>
      )}

      {result && !loading && (
        <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
          {(() => {
            const badge = getVerdictBadgeStyle(result.verdict);
            return (
              <View style={[styles.verdictBanner, { backgroundColor: badge.bg }]}>
                <Ionicons name={badge.icon} size={32} color={badge.fg} />
                <View style={{ marginLeft: 12, flex: 1 }}>
                  <Text style={[styles.verdictTitle, { color: badge.fg }]}>
                    {result.verdict.toUpperCase()}
                  </Text>
                  <Text style={[styles.verdictMeta, { color: badge.fg }]}>
                    Confidence: {(result.confidence * 100).toFixed(1)}% • Risk:{" "}
                    {(result.risk_score * 100).toFixed(0)}%
                    {result.offline_fallback ? " • Offline Cache" : ""}
                  </Text>
                </View>
              </View>
            );
          })()}

          <Text style={[styles.productName, { color: colors.textPrimary }]}>
            {result.product_name}
          </Text>
          <Text style={[styles.productBrand, { color: colors.textSecondary }]}>
            Brand: {result.brand} {result.barcode ? `• Barcode: ${result.barcode}` : ""}
          </Text>

          {result.explanation?.annotated_image_base64 && (
            <Image
              source={{
                uri: `data:image/jpeg;base64,${result.explanation.annotated_image_base64}`,
              }}
              style={styles.annotatedImg}
              resizeMode="contain"
            />
          )}

          <Text style={[styles.subHeader, { color: colors.textPrimary }]}>
            Explainable AI (XAI) Reasoning
          </Text>
          <Text style={[styles.explanationText, { color: colors.textSecondary }]}>
            {result.explanation?.summary}
          </Text>

          <Text style={[styles.subHeader, { color: colors.textPrimary }]}>
            SHAP Feature Attributions
          </Text>
          {(result.explanation?.shap_feature_attributions || []).map((feat, idx) => (
            <View key={idx} style={styles.shapRow}>
              <Text style={[styles.shapLabel, { color: colors.textPrimary }]}>
                {feat.feature.replace(/_/g, " ")} ({feat.value})
              </Text>
              <Text
                style={{
                  fontWeight: "700",
                  color: feat.shap_value > 0 ? colors.haramText : colors.halalText,
                }}
              >
                {feat.shap_value > 0 ? `+${feat.shap_value}` : feat.shap_value}
              </Text>
            </View>
          ))}

          <Text style={[styles.subHeader, { color: colors.textPrimary }]}>
            Ingredient Jurisprudence Breakdown ({result.counts?.total || 0})
          </Text>
          {(result.ingredients || []).map((ing, idx) => {
            const b = getVerdictBadgeStyle(ing.status);
            return (
              <View
                key={idx}
                style={[styles.ingItem, { borderColor: colors.border, backgroundColor: colors.surfaceElevated }]}
              >
                <View style={styles.ingHeader}>
                  <Text style={[styles.ingName, { color: colors.textPrimary }]}>
                    {ing.matched_ingredient}
                  </Text>
                  <View style={[styles.pill, { backgroundColor: b.bg }]}>
                    <Text style={[styles.pillText, { color: b.fg }]}>{ing.status}</Text>
                  </View>
                </View>
                <Text style={[styles.ingEvidence, { color: colors.textSecondary }]}>
                  {ing.evidence}
                </Text>
                <Text style={[styles.ingRef, { color: colors.primary }]}>
                  Ref: {ing.reference} ({ing.source})
                </Text>
              </View>
            );
          })}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  content: { padding: 16, paddingBottom: 40 },
  card: { borderRadius: 16, padding: 16, borderWidth: 1, marginBottom: 16 },
  sectionTitle: { fontSize: 18, fontWeight: "700" },
  sectionSub: { fontSize: 13, marginTop: 4, marginBottom: 14 },
  rowButtons: { flexDirection: "row", gap: 12, marginBottom: 14 },
  actionTile: {
    flex: 1,
    borderRadius: 14,
    paddingVertical: 18,
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
  },
  actionTileText: { fontSize: 14, fontWeight: "700" },
  inlineInputRow: { flexDirection: "row", gap: 8, marginBottom: 12 },
  inlineInput: {
    flex: 1,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
  },
  inlineBtn: { width: 48, borderRadius: 10, alignItems: "center", justifyContent: "center" },
  textArea: {
    borderWidth: 1,
    borderRadius: 10,
    padding: 12,
    fontSize: 14,
    minHeight: 72,
    textAlignVertical: "top",
    marginBottom: 10,
  },
  secondaryBtn: { borderWidth: 1.5, borderRadius: 10, paddingVertical: 11, alignItems: "center" },
  secondaryBtnText: { fontSize: 14, fontWeight: "700" },
  loadingBox: { alignItems: "center", padding: 24 },
  loadingText: { marginTop: 10, fontSize: 13, textAlign: "center" },
  verdictBanner: { flexDirection: "row", alignItems: "center", padding: 14, borderRadius: 12, marginBottom: 12 },
  verdictTitle: { fontSize: 20, fontWeight: "800" },
  verdictMeta: { fontSize: 12, fontWeight: "600", marginTop: 2 },
  productName: { fontSize: 18, fontWeight: "700" },
  productBrand: { fontSize: 13, marginBottom: 12 },
  annotatedImg: { width: "100%", height: 220, borderRadius: 12, marginBottom: 14, backgroundColor: "#000" },
  subHeader: { fontSize: 15, fontWeight: "700", marginTop: 12, marginBottom: 6 },
  explanationText: { fontSize: 13, lineHeight: 19 },
  shapRow: { flexDirection: "row", justifyContent: "space-between", paddingVertical: 5 },
  shapLabel: { fontSize: 13, textTransform: "capitalize" },
  ingItem: { borderWidth: 1, borderRadius: 10, padding: 10, marginBottom: 8 },
  ingHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 4 },
  ingName: { fontSize: 14, fontWeight: "700", textTransform: "capitalize" },
  pill: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 6 },
  pillText: { fontSize: 11, fontWeight: "700" },
  ingEvidence: { fontSize: 12, lineHeight: 17 },
  ingRef: { fontSize: 11, fontWeight: "600", marginTop: 4 },
  cameraContainer: { flex: 1, backgroundColor: "#000" },
  camera: { flex: 1 },
  cameraOverlay: { flex: 1, justifyContent: "space-between", padding: 24, backgroundColor: "rgba(0,0,0,0.2)" },
  cameraHint: {
    color: "#FFF",
    textAlign: "center",
    fontSize: 14,
    fontWeight: "600",
    backgroundColor: "rgba(0,0,0,0.6)",
    padding: 10,
    borderRadius: 10,
    marginTop: 20,
  },
  cameraActions: { flexDirection: "row", justifyContent: "space-around", marginBottom: 20 },
  camBtn: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 20, paddingVertical: 14, borderRadius: 14 },
  camBtnText: { color: "#FFF", fontWeight: "700", fontSize: 15 },
});
