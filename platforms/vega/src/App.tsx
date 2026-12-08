import { WebView } from "@amazon-devices/webview";
import React from "react";
import { BackHandler, StyleSheet, View } from "react-native";
import { allowsNavigation, galleryUri, isExitMessage } from "./web-view";

export default function App() {
  const galleryLoaded = React.useRef(false);
  return (
    <View style={styles.gallery}>
      <WebView
        style={styles.gallery}
        source={{ uri: galleryUri }}
        hasTVPreferredFocus
        allowSystemKeyEvents
        domStorageEnabled
        allowsDefaultMediaControl={false}
        onShouldStartLoadWithRequest={({ url }) => allowsNavigation(url)}
        onLoadStart={() => {
          galleryLoaded.current = false;
        }}
        onLoad={({ nativeEvent }) => {
          galleryLoaded.current = allowsNavigation(nativeEvent.url);
        }}
        onMessage={({ nativeEvent }) => {
          if (isExitMessage(nativeEvent, galleryLoaded.current)) BackHandler.exitApp();
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  gallery: { flex: 1, backgroundColor: "#121214" },
});
