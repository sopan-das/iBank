import "./globals.css";
import type { ReactNode } from "react";

export const metadata = {
  title: { default: "iBank | Digital banking", template: "%s | iBank" },
  description: "A smarter, simpler digital banking experience.",
  applicationName: "iBank",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
