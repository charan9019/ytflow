import './globals.css';
import type { Metadata } from 'next';
export const metadata: Metadata = { title: 'YTFLOW — Your Media. Your Format.', description: 'A simple YouTube media utility for content you are authorized to download.' };
export default function RootLayout({children}:{children:React.ReactNode}) { return <html lang="en"><body>{children}</body></html>; }
