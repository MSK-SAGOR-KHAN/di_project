import React, { useCallback, useEffect, useState } from "react";
import {
  FlatList,
  RefreshControl,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { fetchRemoteHistory, getOfflineCachedScans } from "../services/api";
import { useTheme } from "../theme/ThemeContext";

export default function HistoryScreen({ offlineOnly = false }) {
  const { colors } = useTheme();
  const [items, setItems] = useState([]);
  const [refreshing, setRefreshing] = useState(false);
  const [isOfflineSource, setIsOfflineSource] = useState(offlineOnly);

  const loadData = useCallback(async () => {
    setRefreshing(true);
    try {
      if (offlineOnly) {
        const local = await getOfflineCachedScans();
        setItems(local);
        setIsOfflineSource(true);
      } else {
        const remote = await fetchRemoteHistory();
        setItems(remote);
        setIsOfflineSource(false);
      }
    } catch (_) {
      const local = await getOfflineCachedScans();
      setItems(local);
      setIsOfflineSource(true);
    } finally {
      setRefreshing(false);
    }
  }, [offlineOnly]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const badgeStyle = (verdict) => {
    if (verdict === "Halal") return { bg: colors.halalBg, fg: colors.halalText };
    if (verdict === "Haram") return { bg: colors.haramBg, fg: colors.haramText };
    return { bg: colors.mushboohBg, fg: colors.mushboohText };
  };

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      {isOfflineSource && (
        <View style={[styles.offlineBar, { backgroundColor: colors.surfaceElevated }]}>
          <Ionicons name="cloud-offline-outline" size={16} color={colors.primary} />
          <Text style={[styles.offlineText, { color: colors.textSecondary }]}>
            Showing Locally Cached Scans ({items.length})
          </Text>
        </View>
      )}

      <FlatList
        data={items}
        keyExtractor={(item, index) => String(item.id || item.cached_at || index)}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} />}
        contentContainerStyle={styles.listContent}
        ListEmptyComponent={
          <Text style={[styles.emptyText, { color: colors.textSecondary }]}>
            No scans recorded yet. Scan a product to populate your history.
          </Text>
        }
        renderItem={({ item }) => {
          const b = badgeStyle(item.verdict);
          return (
            <TouchableOpacity
              activeOpacity={0.85}
              style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}
            >
              <View style={styles.rowTop}>
                <Text style={[styles.productTitle, { color: colors.textPrimary }]} numberOfLines={1}>
                  {item.product_name}
                </Text>
                <View style={[styles.badge, { backgroundColor: b.bg }]}>
                  <Text style={[styles.badgeText, { color: b.fg }]}>{item.verdict}</Text>
                </View>
              </View>
              <Text style={[styles.meta, { color: colors.textSecondary }]}>
                {item.brand} {item.barcode ? `• ${item.barcode}` : ""} • Conf:{" "}
                {(item.confidence * 100).toFixed(0)}%
              </Text>
              <Text style={[styles.summary, { color: colors.textSecondary }]} numberOfLines={2}>
                {item.explanation_summary || item.explanation?.summary || ""}
              </Text>
            </TouchableOpacity>
          );
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  offlineBar: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 16, paddingVertical: 10 },
  offlineText: { fontSize: 12, fontWeight: "600" },
  listContent: { padding: 16, paddingBottom: 32 },
  emptyText: { textAlign: "center", marginTop: 48, fontSize: 14 },
  card: { borderRadius: 14, padding: 14, borderWidth: 1, marginBottom: 12 },
  rowTop: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 4 },
  productTitle: { fontSize: 15, fontWeight: "700", flex: 1 },
  badge: { paddingHorizontal: 10, paddingVertical: 3, borderRadius: 8 },
  badgeText: { fontSize: 12, fontWeight: "700" },
  meta: { fontSize: 12, marginBottom: 6 },
  summary: { fontSize: 12, lineHeight: 17 },
});
