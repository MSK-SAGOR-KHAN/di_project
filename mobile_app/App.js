import React, { useEffect, useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";
import { StatusBar } from "expo-status-bar";
import { Ionicons } from "@expo/vector-icons";
import { ThemeProvider, useTheme } from "./src/theme/ThemeContext";
import { clearSession, loadSession } from "./src/services/api";
import LoginScreen from "./src/screens/LoginScreen";
import ScannerScreen from "./src/screens/ScannerScreen";
import HistoryScreen from "./src/screens/HistoryScreen";

function MainShell() {
  const { isDark, colors, toggleTheme } = useTheme();
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(true);
  const [activeTab, setActiveTab] = useState("scan");

  useEffect(() => {
    loadSession()
      .then((sess) => {
        if (sess.token && sess.user) setUser(sess.user);
      })
      .finally(() => setBooting(false));
  }, []);

  const handleLogout = async () => {
    await clearSession();
    setUser(null);
  };

  if (booting) return null;

  if (!user) {
    return (
      <SafeAreaView style={[styles.safe, { backgroundColor: colors.background }]}>
        <StatusBar style={isDark ? "light" : "dark"} />
        <LoginScreen onAuthenticated={(u) => setUser(u)} />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: colors.background }]}>
      <StatusBar style={isDark ? "light" : "dark"} />

      <View
        style={[
          styles.header,
          { backgroundColor: colors.surface, borderBottomColor: colors.border },
        ]}
      >
        <View style={styles.headerLeft}>
          <Ionicons name="shield-checkmark" size={24} color={colors.primary} />
          <View>
            <Text style={[styles.headerTitle, { color: colors.textPrimary }]}>
              HalalVerify AI
            </Text>
            <Text style={[styles.headerUser, { color: colors.textSecondary }]}>
              {user.username}
            </Text>
          </View>
        </View>

        <View style={styles.headerRight}>
          <TouchableOpacity onPress={toggleTheme} style={styles.iconBtn}>
            <Ionicons
              name={isDark ? "sunny" : "moon"}
              size={21}
              color={colors.textPrimary}
            />
          </TouchableOpacity>
          <TouchableOpacity onPress={handleLogout} style={styles.iconBtn}>
            <Ionicons name="log-out-outline" size={22} color={colors.haramText} />
          </TouchableOpacity>
        </View>
      </View>

      <View style={styles.body}>
        {activeTab === "scan" && <ScannerScreen />}
        {activeTab === "history" && <HistoryScreen offlineOnly={false} />}
        {activeTab === "offline" && <HistoryScreen offlineOnly={true} />}
      </View>

      <View
        style={[
          styles.tabBar,
          { backgroundColor: colors.surface, borderTopColor: colors.border },
        ]}
      >
        {[
          { key: "scan", label: "Scan Product", icon: "scan-circle" },
          { key: "history", label: "History", icon: "time" },
          { key: "offline", label: "Offline Cache", icon: "cloud-offline" },
        ].map((tab) => {
          const active = activeTab === tab.key;
          return (
            <TouchableOpacity
              key={tab.key}
              style={styles.tabItem}
              onPress={() => setActiveTab(tab.key)}
            >
              <Ionicons
                name={tab.icon}
                size={23}
                color={active ? colors.primary : colors.textSecondary}
              />
              <Text
                style={[
                  styles.tabLabel,
                  { color: active ? colors.primary : colors.textSecondary },
                ]}
              >
                {tab.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </View>
    </SafeAreaView>
  );
}

export default function App() {
  return (
    <SafeAreaProvider>
      <ThemeProvider>
        <MainShell />
      </ThemeProvider>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
  },
  headerLeft: { flexDirection: "row", alignItems: "center", gap: 10 },
  headerTitle: { fontSize: 17, fontWeight: "800" },
  headerUser: { fontSize: 11 },
  headerRight: { flexDirection: "row", alignItems: "center", gap: 14 },
  iconBtn: { padding: 4 },
  body: { flex: 1 },
  tabBar: { flexDirection: "row", borderTopWidth: 1, paddingVertical: 8 },
  tabItem: { flex: 1, alignItems: "center", justifyContent: "center", gap: 2 },
  tabLabel: { fontSize: 11, fontWeight: "700" },
});
