// Sodiq Balogun
package org.apache.commons.lang3;

import org.apache.commons.lang3.builder.StandardToStringStyle;
import org.apache.commons.lang3.builder.ToStringBuilder;
import org.junit.Test;

import static org.junit.Assert.*;

/** Added for extra coverage */

/**
 * Drives the low-coverage setters/getters and verifies they influence output.
 * Uses JUnit 4 (Lang3 in your snapshot uses junit 4.11).
 */
public class StandardToStringStyleConfigTest {

    static class Demo {
        final int id = 7;
        final String name = "neo";
        final int[] nums = {1, 2};
    }

    @Test
    public void flips_all_feature_flags_and_separators() {
        StandardToStringStyle style = new StandardToStringStyle();

        // Toggle the booleans (covering setters + getters)
        style.setUseClassName(true);
        style.setUseShortClassName(false);
        style.setUseFieldNames(true);
        style.setDefaultFullDetail(true);
        style.setArrayContentDetail(true);

        assertTrue(style.isUseClassName());
        assertFalse(style.isUseShortClassName());
        assertTrue(style.isUseFieldNames());
        assertTrue(style.isDefaultFullDetail());
        assertTrue(style.isArrayContentDetail());

        // Set all separators and delimiters (covering setter/getter rows)
        style.setContentStart("[[");
        style.setContentEnd("]]");
        style.setFieldNameValueSeparator(" = ");
        style.setFieldSeparator(" | ");
        style.setFieldSeparatorAtStart(true);
        style.setFieldSeparatorAtEnd(true);
        style.setArrayStart("<");
        style.setArrayEnd(">");
        style.setArraySeparator("/");
        style.setNullText("<null>");
        style.setSizeStartText("{");
        style.setSizeEndText("}");
        style.setSummaryObjectStartText("<sum:");
        style.setSummaryObjectEndText(">");

        assertEquals("[[", style.getContentStart());
        assertEquals("]]", style.getContentEnd());
        assertEquals(" = ", style.getFieldNameValueSeparator());
        assertEquals(" | ", style.getFieldSeparator());
        assertTrue(style.isFieldSeparatorAtStart());
        assertTrue(style.isFieldSeparatorAtEnd());
        assertEquals("<", style.getArrayStart());
        assertEquals(">", style.getArrayEnd());
        assertEquals("/", style.getArraySeparator());
        assertEquals("<null>", style.getNullText());
        assertEquals("{", style.getSizeStartText());
        assertEquals("}", style.getSizeEndText());
        assertEquals("<sum:", style.getSummaryObjectStartText());
        assertEquals(">", style.getSummaryObjectEndText());

        // Build a string and assert that the style settings are honored.
        Demo d = new Demo();
        String s = new ToStringBuilder(d, style)
                .append("id", d.id)
                .append("name", d.name)
                .append("nums", d.nums, true) // array detail true ? "1/2"
                .toString();

        // sanity: starts with custom delimiters, contains separators and array markers
        assertTrue("content start", s.contains("[["));
        assertTrue("content end", s.contains("]]"));
        assertTrue("uses field names", s.contains("id = 7"));
        assertTrue("field sep", s.contains(" | "));
        assertTrue("array markers", s.contains("<1/2>"));
    }

    @Test
    public void nulls_and_summaries_are_rendered() {
        StandardToStringStyle style = new StandardToStringStyle();
        style.setNullText("<null>");
        style.setSummaryObjectStartText("<sum:");
        style.setSummaryObjectEndText(">");

        String s = new ToStringBuilder(new Object(), style)
                .append("name", (Object) null)  // hit getNullText()
                .append("arr", new int[] {1, 2}, false) // summary form
                .toString();

        assertTrue(s.contains("name=<null>"));
        assertTrue(s.contains("<sum:")); // summary markers present
    }
}