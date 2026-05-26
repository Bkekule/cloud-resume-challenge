interface IntroProps {
  intro: string;
}

export default function Intro(props: IntroProps) {
  return <div className="intro">{props.intro}</div>;
}
