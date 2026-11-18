import { sqliteTable, text, integer } from "drizzle-orm/sqlite-core";

export const accounts = sqliteTable("accounts", {
  owner: text("owner").primaryKey(),
  version: integer("version").notNull(),
  payload: text("payload").notNull(),
});
