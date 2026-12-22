import type { Metadata } from "next";
import { Big_Shoulders, Public_Sans } from "next/font/google";
import Arcade from "@/components/arcade/Arcade";
import SiteFooter from "@/components/SiteFooter";
import SiteHeader from "@/components/SiteHeader";
import "./globals.css";
import "@/components/cards.css";

const display = Big_Shoulders({ subsets: ["latin"], display: "swap", variable: "--font-display", fallback: ["Impact", "sans-serif"] });
const text = Public_Sans({ subsets: ["latin"], display: "swap", variable: "--font-text", fallback: ["system-ui"] });

export const metadata: Metadata = {
  title: "Soccer Trivia Engine",
  description: "A soccer trivia game with questions generated from open player data.",
};

// Runs before first paint so the stored theme never flashes.
const themeScript = `try{var t=localStorage.getItem("theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${text.variable}`} suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: themeScript }} /></head>
      <body>
        <a className="skip" href="#game">Skip to the game</a>
        <SiteHeader />
        <Arcade />
        <main id="game" tabIndex={-1}><div className="wrap">{children}</div></main>
        <SiteFooter />
      </body>
    </html>
  );
}
