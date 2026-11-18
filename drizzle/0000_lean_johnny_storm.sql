CREATE TABLE `accounts` (
	`owner` text PRIMARY KEY NOT NULL,
	`version` integer NOT NULL,
	`payload` text NOT NULL
);
