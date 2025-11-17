// Sodiq Balogun
package org.apache.commons.lang3;


import org.apache.commons.lang3.reflect.TypeUtils;
import org.junit.Test;

import java.lang.reflect.*;
import java.util.*;

import static org.junit.Assert.*;

/** Added for extra coverage */

/**
 * Targets low-coverage TypeUtils methods by reflecting real ParameterizedType,
 * WildcardType, GenericArrayType, and TypeVariable instances from fields.
 */
public class TypeUtilsEdgesTest {

    /** A bag of generic fields that produce the Type shapes we need. */
    static final class Bag<T extends Number> {
        List<String> listOfString;
        List<Integer> listOfInteger;
        Collection<String> collOfString;

        List<? extends CharSequence> listExtendsCharSeq;
        List<? super Number> listSuperNumber;

        List<String>[] arrayOfListString;            // GenericArrayType
        T value;                                      // TypeVariable

        Map<String, Integer> mapStrInt;
    }

    private static Type fieldType(String name) throws Exception {
        Field f = Bag.class.getDeclaredField(name);
        return f.getGenericType();
        // returns ParameterizedType / WildcardType / GenericArrayType / TypeVariable as appropriate
    }

    private static ParameterizedType pType(String name) throws Exception {
        return (ParameterizedType) fieldType(name);
    }

    private static WildcardType wildcard(String name) throws Exception {
        return (WildcardType) ((ParameterizedType) fieldType(name))
                .getActualTypeArguments()[0];
    }

    private static GenericArrayType genArr(String name) throws Exception {
        return (GenericArrayType) fieldType(name);
    }

    @Test
    public void assignability_genericArray_overloads() throws Exception {
        // src: List<String>[]  (GenericArrayType)
        GenericArrayType src = genArr("arrayOfListString");
        // dest: Object[] (raw array Class token)
        Type dest = Object[].class;

        // Drive isAssignable(Type, Type, Map) and the array-specific overload
        assertTrue(TypeUtils.isAssignable(src, dest));
        assertTrue(TypeUtils.isArrayType(src));
        // component should be ParameterizedType List<String>
        Type component = TypeUtils.getArrayComponentType(src);
        assertEquals(List.class, TypeUtils.getRawType(component, null));
    }

    @Test
    public void assignability_wildcards_upper_and_lower() throws Exception {
        // List<String> -> List<? extends CharSequence> : true
        ParameterizedType listStr = pType("listOfString");
        ParameterizedType listInt = pType("listOfInteger");
        WildcardType extendsCs = wildcard("listExtendsCharSeq");
        WildcardType superNum  = wildcard("listSuperNumber");

        // Explicitly hit isAssignable(Type, WildcardType, Map)
        assertTrue(TypeUtils.isAssignable(listStr.getActualTypeArguments()[0], extendsCs));
        assertTrue(TypeUtils.isAssignable(listInt.getActualTypeArguments()[0], superNum));

        // negative case to cover false branch
        assertFalse(TypeUtils.isAssignable(listStr.getActualTypeArguments()[0], superNum));
    }

    @Test
    public void assignability_parameterized_and_raw_variants() throws Exception {
        Type listStr = fieldType("listOfString");
        Type listInt = fieldType("listOfInteger");
        Type rawList = List.class;

        // Parameterized -> raw (true); raw -> parameterized (false)
        assertTrue(TypeUtils.isAssignable(listStr, rawList));
        assertFalse(TypeUtils.isAssignable(rawList, listStr));

        // incompatible parameterizations
        assertFalse(TypeUtils.isAssignable(listStr, listInt));
    }

    @Test
    public void getTypeArguments_variants_and_rawType_extraction() throws Exception {
        // ParameterizedType variant
        ParameterizedType mapPT = pType("mapStrInt");
        Map<TypeVariable<?>, Type> m1 =
                TypeUtils.getTypeArguments(mapPT, Map.class);
        assertEquals(String.class, m1.get(Map.class.getTypeParameters()[0]));
        assertEquals(Integer.class, m1.get(Map.class.getTypeParameters()[1]));

        // Type,Class,Map variant
        Map<TypeVariable<?>, Type> m2 =
                TypeUtils.getTypeArguments(fieldType("listOfString"), List.class);
        assertEquals(String.class, m2.get(List.class.getTypeParameters()[0]));

        // getRawType(Type, Type) and getRawType(ParameterizedType)
        assertEquals(Map.class, TypeUtils.getRawType(mapPT, null));
        assertEquals(List.class, TypeUtils.getRawType(fieldType("listOfString"), null));
    }

    @Test
    public void substitute_and_typesSatisfyVariables_cover_edges() throws Exception {
        // Replace TypeVariable T (extends Number) with Long
        TypeVariable<?> tv = Bag.class.getTypeParameters()[0];
        Map<TypeVariable<?>, Type> mapping = new HashMap<>();
        mapping.put(tv, Long.class);

        // typesSatisfyVariables: Long satisfies T extends Number
        Map<TypeVariable<?>, Type> constraints = new HashMap<>();
        constraints.put(tv, Long.class);
        assertTrue(TypeUtils.typesSatisfyVariables(constraints));

        // Failing case: String does not satisfy T extends Number
        constraints.put(tv, String.class);
        assertFalse(TypeUtils.typesSatisfyVariables(constraints));
    }

    @Test
    public void isInstance_on_parameterized_and_wildcard_targets() throws Exception {
        List<String> data = Arrays.asList("a", "b");
        Type listOfString = fieldType("listOfString");
        assertTrue(TypeUtils.isInstance(data, listOfString));

        Type listExtendsCs = fieldType("listExtendsCharSeq");
        assertTrue(TypeUtils.isInstance(Arrays.asList("x"), listExtendsCs));
        assertFalse(TypeUtils.isInstance(Arrays.asList(1, 2), listExtendsCs));
    }
}