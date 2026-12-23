export const MINIMUM_AGE = 13;
export const BORN_KEY = "grasp-born"; // sessionStorage: carried from sign-up to the agreement, then removed
export const BLOCK_KEY = "grasp-age-block"; // localStorage: stops simply trying another date

export function ageFrom(born: string): number {
  const b = new Date(`${born}T00:00:00`);
  const now = new Date();
  const hadBirthday = now.getMonth() > b.getMonth() || (now.getMonth() === b.getMonth() && now.getDate() >= b.getDate());
  return now.getFullYear() - b.getFullYear() - (hadBirthday ? 0 : 1);
}
