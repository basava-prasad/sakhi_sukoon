import type { Metadata } from "next";
import { createClient } from "@/lib/supabase/server";
import { getActiveProducts } from "@/services/product.service";

// TEMPORARY connection test — delete this folder once the storefront is wired up.
export const dynamic = "force-dynamic";
export const metadata: Metadata = { robots: { index: false, follow: false } };

export default async function TestSupabasePage() {
  let result: Awaited<ReturnType<typeof getActiveProducts>>;
  try {
    const supabase = await createClient();
    result = await getActiveProducts(supabase);
  } catch (e) {
    result = {
      data: null,
      error: e instanceof Error ? e.message : "Unexpected connection error",
    };
  }

  return (
    <main className="mx-auto max-w-2xl p-8">
      <h1 className="mb-4 text-2xl font-semibold">Supabase connection test</h1>

      {result.error !== null ? (
        <p role="alert" className="text-red-600">
          Connection failed: {result.error}
        </p>
      ) : result.data.length === 0 ? (
        <p>Connected, but no active products were returned.</p>
      ) : (
        <>
          <p className="mb-4 text-green-700">
            Connected. {result.data.length} product(s) returned.
          </p>
          <ul className="space-y-3">
            {result.data.map((p) => (
              <li key={p.id} className="rounded border p-4">
                <div className="font-medium">{p.name}</div>
                <div className="text-sm text-gray-600">
                  /{p.slug} · {p.price !== null ? `₹${p.price}` : "no price"}
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
    </main>
  );
}
