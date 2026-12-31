import "./globals.css";
import "./portal.css";
import { SessionGuard } from "@/components/session-guard";
import { SystemBrandingProvider } from "@/components/system-branding";

export const metadata = {
  title: "Thor Pesquisador",
  description: "Instrumentos de pesquisa dinamicos"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body><SystemBrandingProvider><SessionGuard>{children}</SessionGuard></SystemBrandingProvider></body>
    </html>
  );
}
