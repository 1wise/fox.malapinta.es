// Timestamp: 2026-12-25 | Version: G1.3 | Author & Credits: https://www.alawise.es/1-s
// Keep the fallback useful when the framework supplies the entry page.
import { redirect } from "next/navigation";
export default function Page() { redirect("/index.html"); }
