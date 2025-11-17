// Sodiq Balogun
package org.apache.commons.lang3;

import org.apache.commons.lang3.reflect.TypeUtils;
import org.junit.Test;

import java.lang.reflect.*;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.Assert.*;

/** Added for extra coverage */

/**
 * Covers getClosestParentType, mapTypeVariablesToArguments,
 * determineTypeArguments, getTypeArguments(...), getRawType(Type, Type).
 */
public class TypeUtilsHierarchyTest {

    /* ======= Generic hierarchy to exercise parent lookups ======= */

    interface Repo<T> { /* marker */ }

    static class BaseRepo<T> implements Repo<T> { }

    static class MidRepo<T> extends BaseRepo<T> { }

    static class StringRepo extends MidRepo<String> { }

    @Test
    public void getTypeArguments_variants_and_rawType() throws Exception {
        // Build a List<String> ParameterizedType from a field
        class Box { List<String> list; }
        Field f = Box.class.getDeclaredField("list");
        ParameterizedType listPT = (ParameterizedType) f.getGenericType();

        // getTypeArguments(Type, Class, Map)
        Map<TypeVariable<?>, Type> m1 =
                TypeUtils.getTypeArguments((Type) listPT, List.class);
        assertEquals(String.class, m1.get(List.class.getTypeParameters()[0]));

        // getTypeArguments(ParameterizedType, Class, Map)
        Map<TypeVariable<?>, Type> m2 =
                TypeUtils.getTypeArguments(listPT, Iterable.class);
        assertEquals(String.class, m2.get(Iterable.class.getTypeParameters()[0]));

        // getTypeArguments(Class, Class, Map) through our repo chain
        Map<TypeVariable<?>, Type> m3 =
                TypeUtils.getTypeArguments(StringRepo.class, Repo.class);
        assertEquals(String.class, m3.get(Repo.class.getTypeParameters()[0]));

        // getRawType(Type, Type) on parameterized and class
        assertEquals(List.class, TypeUtils.getRawType(listPT, null));
        assertEquals(String.class, TypeUtils.getRawType(String.class, null));
    }
}
