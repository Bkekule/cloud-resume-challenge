import { NavLink } from "react-router-dom";

interface NavLinkItem {
  label: string;
  to: string;
}

export default function Header() {
  const links: NavLinkItem[] = [
    { label: "Home", to: "/" },
    { label: "Resume", to: "/resume" },
    { label: "Projects", to: "/projects" },
  ];

  return (
    <header>
      <nav>
        {links.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            className={({ isActive }) => (isActive ? "active" : undefined)}
            // aria-current="page" is set automatically by NavLink when active
            end={link.to === "/"}
          >
            {link.label}
          </NavLink>
        ))}
      </nav>
    </header>
  );
}
