#!/usr/bin/env bun

const csvFile = await Bun.file("unified_course_data.csv").text();
const lines = csvFile.trim().split("\n");
const headers = lines[0].split(",");

const sqlStatements: string[] = [];

// Skip header row
for (let i = 1; i < lines.length; i++) {
  const line = lines[i];
  const values = line.split(",");

  const courseName = values[0]?.replace(/'/g, "''") || "";
  const courseOrganiser = values[1]?.replace(/'/g, "''") || "";
  const courseCode = values[2]?.replace(/'/g, "''") || "";
  const meanCourseMark = values[3] || "NULL";
  const standardDeviation = values[4] || "NULL";
  const academicYear = values[5]?.replace(/'/g, "''") || "";

  // Skip if missing required fields
  if (!courseCode || !academicYear) continue;

  const sql = `INSERT INTO categories_coursestats (course_code, course_name, course_organiser, mean_mark, std_deviation, academic_year)
VALUES ('${courseCode}', '${courseName}', '${courseOrganiser}', ${meanCourseMark}, ${standardDeviation}, '${academicYear}');`;

  sqlStatements.push(sql);
}

// Write to file
await Bun.write("migrate_course_stats.sql", sqlStatements.join("\n\n"));

console.log(`✅ Generated ${sqlStatements.length} SQL statements`);
console.log(`📝 Written to migrate_course_stats.sql`);
