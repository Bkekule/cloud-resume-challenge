import { useEffect } from "react";
import "css/default.css";
import Header from "comps/Header";
import { Outlet, useLocation } from "react-router-dom";

export default function Layout() {
  const { pathname: location } = useLocation();

  useEffect(() => {
    let pageName = "home";
    if (location === "/resume") {
      pageName = "resume";
    } else if (location.startsWith("/projects")) {
      pageName = "projects";
    } else if (location.startsWith("/home/blog")) {
      pageName = "posts";
    }
    document.body.classList.add(pageName);
    return () => {
      document.body.classList.remove(pageName);
    };
  }, [location]);

  return (
    <>
      <Header />
      <Outlet />
    </>
  );
}
