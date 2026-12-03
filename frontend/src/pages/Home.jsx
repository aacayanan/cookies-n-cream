import { Link, Navigate } from "react-router-dom";
import { buttonVariants } from "@/components/ui/button";
import { isAuthenticated } from "@/lib/auth";
import heroImage from "@/assets/ice-truck.png";

// Public landing page. Basic information only for now — polish later.
function Home() {
  if (isAuthenticated()) {
    return <Navigate replace to="/dashboard" />;
  }

  return (
    <main className="flex min-h-svh flex-col bg-background">
      <header className="flex items-center justify-between border-b border-border px-6 py-4 sm:px-8 lg:px-12">
        <span className="text-base font-semibold tracking-tight">ICE TRACK</span>
        <div className="flex items-center gap-2">
          <Link to="/login" className={buttonVariants()}>
            Sign in
          </Link>
        </div>
      </header>

      <section className="relative mx-auto flex w-full max-w-7xl flex-1 flex-col items-center justify-center gap-10 overflow-hidden px-6 py-16 sm:px-8 xl:max-w-none xl:items-start xl:px-12">
        <img
          src={heroImage}
          alt=""
          aria-hidden="true"
          className="w-full max-w-xl select-none xl:pointer-events-none xl:absolute xl:top-1/2 xl:right-12 xl:h-[84%] xl:w-auto xl:max-w-none xl:-translate-y-1/2 xl:translate-x-[12%]"
        />
        <div className="relative z-10 max-w-xl text-center xl:max-w-md xl:text-left">
          <h1 className="text-4xl font-semibold tracking-tight text-foreground md:text-5xl">
            ICE TRACK
          </h1>
          <p className="mt-4 text-lg text-muted-foreground">
            Business management for customers, orders, inventory, shipments,
            and trouble tickets — one place to keep operations on track.
          </p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:justify-center md:justify-start">
            <Link
              to="/login"
              className={buttonVariants({ size: "lg" })}
            >
              Sign in to get started
            </Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-border px-6 py-4 text-center text-sm text-muted-foreground sm:px-8 lg:px-12">
        Built by the Cookies & Cream team
      </footer>
    </main>
  );
}

export default Home;
