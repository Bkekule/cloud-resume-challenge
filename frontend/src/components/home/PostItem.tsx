import { NavLink } from "react-router-dom";

interface PostItemProps {
  handle: string;
  date: string;
  title: string;
}

export default function PostItem(props: PostItemProps) {
  return (
    <nav className={props.handle}>
      <div className="date">{props.date}</div>
      <NavLink
        key={props.handle}
        to={`/home/blog/${props.date}/${props.handle}`}
        className={({ isActive }) => (isActive ? "active" : undefined)}
      >
        {props.title}
      </NavLink>
    </nav>
  );
}
